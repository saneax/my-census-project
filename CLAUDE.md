# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A small Python tool that scrapes Indian Census data from censusindia.gov.in via its official JSON API. It is intentionally polite (random 1.5–4 second delays between requests, retry logic with exponential backoff, respects already-downloaded files) and disables SSL verification because the site uses a self-signed certificate.

## Development Commands

- **Run the scraper:** `python census_scraper.py`
- **Run with custom output dir:** `python census_scraper.py -o my_data`
- **Run with custom batch size:** `python census_scraper.py -b 100`
- **Run tests:** `python test_scraper.py`
- **Install dependencies:** `pip install -r requirements.txt`

There is no formal test runner (pytest, unittest) configured; the only tests are the two smoke-test functions in `test_scraper.py`.

## Architecture

- **`census_scraper.py`** contains a single class `EthicalCensusScraper`.
  - `fetch_all_tables()` paginates through the Census API (`/api/tables/data/global/census_tables/{limit}/{offset}/`) to collect all ~779 table metadata entries.
  - `process_and_download()` flattens entries into a uniform list of "download entries." A table may have direct `links` or may contain nested `items` (state-level sub-tables), each with their own `links`. It prefers spreadsheet formats (`xlsx`, `xls`, `csv`) over `pdf`.
  - `organize_file_path()` builds a nested path: `{output_dir}/{year}/{series_name}/{table_id}/{filename}.{ext}`.
  - `download_file()` skips existing files, streams downloads in chunks, and counts successes/failures/skips in `self.stats`.
- **`test_scraper.py`** has two smoke tests: `test_api_connection()` (hits the live API with a small batch) and `test_file_organization()` (validates path construction from a sample record).
- **Output:** Files are written to `census_data/` (or the `-o` override). Already-fetched data is stored in `my_data/`.

## Key Behaviors to Preserve

- Always call `polite_delay()` before any HTTP request; do not remove the delay logic.
- SSL verification is intentionally disabled (`verify=False`) because the upstream site has certificate issues.
- Existing files are skipped on re-runs; do not change this default.
- The `SERIES_MAP` dict maps numeric series IDs to directory names.

## Dependencies

See `requirements.txt`:
- `requests>=2.31.0`
- `beautifulsoup4>=4.12.0`
- `lxml>=4.9.0`
