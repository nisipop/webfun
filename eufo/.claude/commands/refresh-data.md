Run the EuroUFO scraper to refresh the dataset, then report a summary of what was fetched.

Steps:
1. Run `python helper/euroufo_scraper.py` (auto-detect method)
2. Check that `data/ufo_sightings.json` was updated (file size, record count)
3. Report: total records, date range, countries covered, and any errors or warnings from the scraper output
