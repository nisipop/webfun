# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**UFO Sightings Explorer** - A static interactive web application visualizing UFO sighting data from the EuroUFO Index dataset. Part of a broader "webfun" test project for experimenting with web features in JS.

No build system, package manager, or backend server — this is a pure vanilla JS/HTML/CSS static site loaded directly in the browser.

## Data Pipeline

```
EuroUFO.net → helper/euroufo_scraper.py → data/ufo_sightings.json → index.html (client-side)
```

### Running the scraper

```bash
pip install requests beautifulsoup4 playwright pandas
playwright install chromium

# Auto-detect method:
python helper/euroufo_scraper.py

# Force specific method:
python helper/euroufo_scraper.py --method playwright
python helper/euroufo_scraper.py --method requests
```

Outputs: `euroufo_sightings.csv`, `euroufo_sightings.json`, and debug files.

### Serving the frontend locally

```bash
# Python (simplest):
python -m http.server 8080

# Node.js alternative:
npx serve .
```

## Architecture

**Technology stack:**
- Map: Leaflet.js + Leaflet.markercluster plugin
- Charts: Chart.js
- No transpiler, no bundler — libraries loaded via CDN or `/lib/` folder

**Planned file structure** (per `helper/SPECS.md`):
```
index.html
styles.css
app.js
data/ufo_sightings.json
lib/  (leaflet.js, leaflet.css, chart.js, etc.)
```

**JSON data schema:**
```json
{
  "id": "EU1234",
  "date": "2021-07-11",
  "year": 2021,
  "month": 7,
  "country": "Germany",
  "city": "Munich",
  "lat": 48.1351,
  "lon": 11.5820,
  "source": "CENAP",
  "shape": "triangle",
  "description": "...",
  "url": "https://www.euroufo.net/case/1234"
}
```

**UI layout:**
- Filter bar: year range slider, country filter, reset
- Map (70%): Leaflet interactive map with clustered markers
- Sidebar (30%): Timeline chart, country stats bar chart, hotspot list
- Detail panel: modal on marker click

**Design theme** (dark/space):
```
background: #0b0e17
panel:      #111426
highlight:  #00e0ff
marker:     #ffd166
```
Fonts: Inter, Space Grotesk

## Key Reference

`helper/SPECS.md` contains the full technical specification including the 9-step implementation plan.
