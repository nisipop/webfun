#!/usr/bin/env python3
"""
Euro UFO Index Scraper
======================
Scrapes sighting data from https://www.euroufo.net/euroufo-index/

Two approaches:
  1. requests + BeautifulSoup (fast, works if the search is server-rendered)
  2. Playwright (headless browser, works if JS-rendered search results)

Usage:
  pip install requests beautifulsoup4 playwright pandas
  playwright install chromium

  python euroufo_scraper.py                  # tries requests first, falls back to playwright
  python euroufo_scraper.py --method playwright  # force headless browser
  python euroufo_scraper.py --method requests    # force requests only

Output:
  euroufo_sightings.csv  — all scraped sightings
  euroufo_sightings.json — same data in JSON format
"""

import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Approach 1: requests + BeautifulSoup
# ---------------------------------------------------------------------------

def scrape_with_requests(base_url: str, max_pages: int = 100) -> list[dict]:
    """Try scraping with plain HTTP requests."""
    import requests
    from bs4 import BeautifulSoup

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })

    sightings = []

    # Step 1: Load the index page and inspect the form / search mechanism
    print("[requests] Loading index page...")
    resp = session.get(base_url, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Debug: save raw HTML for inspection
    Path("debug_index_page.html").write_text(resp.text, encoding="utf-8")
    print(f"[requests] Saved raw HTML to debug_index_page.html ({len(resp.text)} chars)")

    # Look for forms
    forms = soup.find_all("form")
    print(f"[requests] Found {len(forms)} form(s) on page")
    for i, form in enumerate(forms):
        action = form.get("action", "N/A")
        method = form.get("method", "GET")
        inputs = form.find_all("input")
        print(f"  Form {i}: action={action}, method={method}, inputs={len(inputs)}")
        for inp in inputs:
            print(f"    - {inp.get('name', '?')}: type={inp.get('type', '?')}, value={inp.get('value', '')}")

    # Look for tables (might contain sighting data directly)
    tables = soup.find_all("table")
    print(f"[requests] Found {len(tables)} table(s)")
    for i, table in enumerate(tables):
        rows = table.find_all("tr")
        print(f"  Table {i}: {len(rows)} rows")
        if rows:
            sightings.extend(_parse_table(table))

    # Look for iframes (the search might be embedded)
    iframes = soup.find_all("iframe")
    print(f"[requests] Found {len(iframes)} iframe(s)")
    for iframe in iframes:
        src = iframe.get("src", "")
        print(f"  iframe src: {src}")
        if src and src.startswith("http"):
            print(f"[requests] Fetching iframe: {src}")
            try:
                iframe_resp = session.get(src, timeout=30)
                iframe_soup = BeautifulSoup(iframe_resp.text, "html.parser")
                Path("debug_iframe.html").write_text(iframe_resp.text, encoding="utf-8")
                print(f"[requests] Saved iframe HTML to debug_iframe.html")
                tables = iframe_soup.find_all("table")
                for table in tables:
                    sightings.extend(_parse_table(table))
            except Exception as e:
                print(f"  Error fetching iframe: {e}")

    # Look for JSON data embedded in scripts (common with WordPress + DataTables)
    scripts = soup.find_all("script")
    for script in scripts:
        text = script.string or ""
        # Look for JSON arrays that might contain sighting data
        if "sighting" in text.lower() or "ufo" in text.lower() or "report" in text.lower():
            print(f"[requests] Found potentially relevant script ({len(text)} chars)")
            # Try to extract JSON
            json_matches = re.findall(r'\[{.*?}\]', text, re.DOTALL)
            for match in json_matches:
                try:
                    data = json.loads(match)
                    if isinstance(data, list) and len(data) > 0:
                        print(f"  Extracted {len(data)} records from embedded JSON")
                        sightings.extend(data)
                except json.JSONDecodeError:
                    pass

    # Try common WordPress REST API / AJAX patterns
    wp_api_urls = [
        base_url.rstrip("/") + "/wp-json/wp/v2/posts?per_page=100",
        base_url.rstrip("/") + "/wp-json/wp/v2/pages",
        "https://www.euroufo.net/wp-admin/admin-ajax.php",
    ]
    for api_url in wp_api_urls:
        try:
            print(f"[requests] Trying WP API: {api_url}")
            r = session.get(api_url, timeout=15)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                data = r.json()
                print(f"  Got {len(data) if isinstance(data, list) else 'object'} from WP API")
                Path(f"debug_wp_api_{api_url.split('/')[-1]}.json").write_text(
                    json.dumps(data, indent=2), encoding="utf-8"
                )
        except Exception as e:
            print(f"  Error: {e}")

    return sightings


def _parse_table(table) -> list[dict]:
    """Parse an HTML table into a list of dicts."""
    rows = table.find_all("tr")
    if not rows:
        return []

    # Get headers from first row
    headers = []
    header_row = rows[0]
    for th in header_row.find_all(["th", "td"]):
        headers.append(th.get_text(strip=True))

    if not headers:
        return []

    results = []
    for row in rows[1:]:
        cells = row.find_all(["td", "th"])
        if len(cells) == len(headers):
            record = {}
            for header, cell in zip(headers, cells):
                record[header] = cell.get_text(strip=True)
                # Also grab any links
                link = cell.find("a")
                if link and link.get("href"):
                    record[f"{header}_url"] = link["href"]
            results.append(record)

    return results


# ---------------------------------------------------------------------------
# Approach 2: Playwright (headless browser)
# ---------------------------------------------------------------------------

def scrape_with_playwright(base_url: str, max_pages: int = 100) -> list[dict]:
    """Scrape using a headless browser for JS-rendered content."""
    from playwright.sync_api import sync_playwright

    sightings = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        print("[playwright] Loading index page...")
        page.goto(base_url, wait_until="networkidle", timeout=60000)
        time.sleep(3)  # extra wait for dynamic content

        # Save rendered HTML
        html = page.content()
        Path("debug_rendered_page.html").write_text(html, encoding="utf-8")
        print(f"[playwright] Saved rendered HTML ({len(html)} chars)")

        # Screenshot for visual debugging
        page.screenshot(path="debug_screenshot.png", full_page=True)
        print("[playwright] Saved screenshot to debug_screenshot.png")

        # Check for search forms / inputs
        inputs = page.query_selector_all("input, select, textarea")
        print(f"[playwright] Found {len(inputs)} input elements")
        for inp in inputs:
            name = inp.get_attribute("name") or ""
            type_ = inp.get_attribute("type") or ""
            placeholder = inp.get_attribute("placeholder") or ""
            print(f"  input: name={name}, type={type_}, placeholder={placeholder}")

        # Try to trigger a search with empty/wildcard query to get all results
        search_input = page.query_selector(
            'input[type="search"], input[type="text"], input[name*="search"], '
            'input[placeholder*="search" i], input[placeholder*="Search" i]'
        )

        if search_input:
            print("[playwright] Found search input, attempting wildcard search...")
            search_input.click()
            search_input.fill("*")
            page.keyboard.press("Enter")
            time.sleep(5)
            html = page.content()
            Path("debug_search_results.html").write_text(html, encoding="utf-8")
            page.screenshot(path="debug_search_results.png", full_page=True)

        # Try clicking any "search" or "submit" buttons
        buttons = page.query_selector_all("button, input[type='submit']")
        for btn in buttons:
            text = btn.inner_text() if btn.is_visible() else ""
            print(f"  button: {text}")

        # Parse any tables in the rendered page
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(page.content(), "html.parser")
        tables = soup.find_all("table")
        print(f"[playwright] Found {len(tables)} table(s) in rendered page")
        for table in tables:
            sightings.extend(_parse_table(table))

        # Also try to intercept network requests for data
        # Re-load with request interception
        print("[playwright] Re-loading with network monitoring...")
        api_responses = []

        def handle_response(response):
            url = response.url
            content_type = response.headers.get("content-type", "")
            if "json" in content_type or "csv" in content_type:
                try:
                    body = response.text()
                    api_responses.append({
                        "url": url,
                        "status": response.status,
                        "content_type": content_type,
                        "body": body[:5000]
                    })
                except:
                    pass

        page.on("response", handle_response)
        page.reload(wait_until="networkidle")
        time.sleep(5)

        if api_responses:
            print(f"[playwright] Captured {len(api_responses)} JSON/CSV responses:")
            for r in api_responses:
                print(f"  {r['url'][:100]} ({r['status']}, {r['content_type']})")
            Path("debug_api_responses.json").write_text(
                json.dumps(api_responses, indent=2), encoding="utf-8"
            )

        browser.close()

    return sightings


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def save_results(sightings: list[dict], prefix: str = "euroufo_sightings"):
    """Save results to CSV and JSON."""
    if not sightings:
        print("\nNo sightings data found. Check the debug_* files for clues.")
        print("The site may require:")
        print("  - Login/registration")
        print("  - Manual CAPTCHA solving")
        print("  - A specific search query")
        print("\nYou can inspect debug_index_page.html or debug_rendered_page.html")
        print("to understand the page structure and adapt the scraper.")
        return

    # CSV
    csv_path = f"{prefix}.csv"
    all_keys = set()
    for s in sightings:
        all_keys.update(s.keys())
    all_keys = sorted(all_keys)

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()
        writer.writerows(sightings)

    # JSON
    json_path = f"{prefix}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(sightings, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(sightings)} sightings to:")
    print(f"  {csv_path}")
    print(f"  {json_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Scrape Euro UFO Index")
    parser.add_argument("--url", default="https://www.euroufo.net/euroufo-index/",
                        help="URL of the Euro UFO Index page")
    parser.add_argument("--method", choices=["requests", "playwright", "auto"],
                        default="auto", help="Scraping method")
    parser.add_argument("--max-pages", type=int, default=100,
                        help="Max pages to scrape")
    args = parser.parse_args()

    sightings = []

    if args.method in ("auto", "requests"):
        try:
            print("=" * 60)
            print("APPROACH 1: requests + BeautifulSoup")
            print("=" * 60)
            sightings = scrape_with_requests(args.url, args.max_pages)
            if sightings:
                print(f"\n✓ Got {len(sightings)} records with requests!")
        except Exception as e:
            print(f"\n✗ requests approach failed: {e}")
            import traceback
            traceback.print_exc()

    if not sightings and args.method in ("auto", "playwright"):
        try:
            print("\n" + "=" * 60)
            print("APPROACH 2: Playwright (headless browser)")
            print("=" * 60)
            sightings = scrape_with_playwright(args.url, args.max_pages)
            if sightings:
                print(f"\n✓ Got {len(sightings)} records with Playwright!")
        except Exception as e:
            print(f"\n✗ Playwright approach failed: {e}")
            import traceback
            traceback.print_exc()

    save_results(sightings)


if __name__ == "__main__":
    main()
