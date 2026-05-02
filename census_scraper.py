#!/usr/bin/env python3
"""
Ethical Census India Data Scraper
Downloads Excel files from censusindia.gov.in via the official API
with polite delays, proper headers, and error handling.

API Endpoint: https://censusindia.gov.in/nada/index.php/api/tables/data/global/census_tables/{limit}/{offset}/
"""

import os
import sys
import time
import random
import json
import urllib3
from pathlib import Path
from typing import List, Dict, Optional, Set
from datetime import datetime

import requests
from bs4 import BeautifulSoup


# Disable SSL warnings for this scraper (the site has certificate issues)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class EthicalCensusScraper:
    """
    A polite, ethical web scraper for Indian Census data using the official API.
    """

    # Series mapping (ID to Name)
    SERIES_MAP = {
        1: "Age",
        2: "Area_households_and_populations",
        3: "Decadal_variation_in_population",
        4: "Disability",
        5: "Education",
        6: "Female_headed_households",
        7: "Fertility",
        8: "General_economic_tables",
        9: "Household",
        10: "Houselisting_and_Housing_Census_data",
        11: "Languages",
        12: "Marital_status",
        13: "Migration",
        14: "Primary_Census_Abstract",
        15: "Religion",
        16: "Scheduled_Castes",
        17: "Scheduled_Tribes",
        18: "Slums",
        19: "Towns_villages_directories_and_geo_codes",
        20: "Villages_by_population_size_class",
        21: "Workers",
        22: "Social_and_Cultural",
    }

    def __init__(self, output_dir: str = "census_data", batch_size: int = 50):
        """
        Initialize the scraper.

        Args:
            output_dir: Directory to save downloaded files
            batch_size: Number of tables to fetch per API call
        """
        self.api_base = "https://censusindia.gov.in/nada/index.php/api/tables/data/global/census_tables"
        self.output_dir = Path(output_dir)
        self.batch_size = batch_size
        self.session = requests.Session()

        # Realistic browser headers
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Referer': 'https://censusindia.gov.in/census.website/data/census-tables',
        }

        # Statistics
        self.stats = {
            'total_tables': 0,
            'files_with_links': 0,
            'downloaded': 0,
            'pdf_downloaded': 0,
            'skipped': 0,
            'failed': 0,
            'start_time': None,
            'end_time': None,
        }

    def polite_delay(self, min_seconds: float = 1.5, max_seconds: float = 4.0):
        """
        Add a random delay to be polite to the server.
        This helps avoid being detected as a bot and reduces server load.
        """
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        return delay

    def get_api_data(self, offset: int = 0, limit: Optional[int] = None,
                     series_id: Optional[str] = None, census_year: Optional[str] = None) -> Optional[Dict]:
        """
        Fetch data from the Census API.

        Args:
            offset: Pagination offset
            limit: Number of items to fetch (uses batch_size if not specified)
            series_id: Optional series filter
            census_year: Optional year filter

        Returns:
            API response data or None on error
        """
        limit = limit or self.batch_size
        url = f"{self.api_base}/{limit}/{offset}/"

        params = {}
        if series_id:
            params['series_id'] = series_id
        if census_year:
            params['census_year'] = census_year

        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.polite_delay()
                response = self.session.get(
                    url,
                    headers=self.headers,
                    params=params,
                    verify=False,
                    timeout=30
                )
                response.raise_for_status()
                return response.json()

            except requests.RequestException as e:
                print(f"  [RETRY] API fetch attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    # Exponential backoff
                    time.sleep(2 ** (attempt + 1) + random.uniform(0.5, 2.0))
                else:
                    print(f"  [ERROR] Failed to fetch data after {max_retries} attempts")
                    return None

    def get_safe_filename(self, text: str) -> str:
        """
        Convert text to a safe filename.
        Removes/replaces characters that are not safe for filenames.
        """
        # Replace invalid characters with underscores
        safe_chars = []
        for c in text:
            if c.isalnum() or c in (' ', '-', '_', '.', '(', ')', '[', ']'):
                safe_chars.append(c)
            else:
                safe_chars.append('_')

        filename = ''.join(safe_chars).strip()
        # Collapse multiple spaces/underscores
        while '  ' in filename:
            filename = filename.replace('  ', ' ')
        while '__' in filename:
            filename = filename.replace('__', '_')

        return filename

    def organize_file_path(self, table: Dict, link: Dict, sub_table: Optional[Dict] = None) -> Path:
        """
        Determine the appropriate file path for a download.

        Creates a directory structure:
        census_data/{year}/{series}/{table_id}/{state}/filename.xlsx
        """
        year = str(table.get('census_year', 'unknown'))

        # Get series name from ID
        series_id = None
        series_name = "Unknown"
        if table.get('series'):
            series_id = table['series'][0].get('series_id') if table['series'] else None
            series_name = self.SERIES_MAP.get(series_id, f"Series_{series_id}")

        table_id = table.get('table_id', 'unknown')

        # For state-level sub-tables, use the sub-table's state_name
        state_name = ''
        if sub_table and sub_table.get('state_name'):
            state_name = sub_table['state_name']
        elif table.get('state_name'):
            state_name = table['state_name']

        # Build filename with lowercase extension for consistency
        ext = link['format'].lower()
        if sub_table:
            # State-level file: use table title + state name
            title = table.get('title', table_id)
            safe_state = self.get_safe_filename(state_name)
            filename = f"{safe_state}.{ext}"
        elif state_name:
            filename = f"{self.get_safe_filename(state_name)}.{ext}"
        else:
            # Use the table title for filename
            title = table.get('title', table_id)
            filename = f"{self.get_safe_filename(title)}.{ext}"

        # Build directory path
        file_path = self.output_dir / year / series_name / table_id / filename
        return file_path

    def download_file(self, url: str, filepath: Path, max_retries: int = 3) -> bool:
        """
        Download a file with retry logic.

        Args:
            url: URL to download from
            filepath: Path to save the file
            max_retries: Number of retry attempts

        Returns:
            True if download successful, False otherwise
        """
        if filepath.exists():
            print(f"    [SKIP] Already exists: {filepath.name}")
            self.stats['skipped'] += 1
            return True

        for attempt in range(max_retries):
            try:
                self.polite_delay(min_seconds=1.0, max_seconds=2.5)
                response = self.session.get(url, headers=self.headers, stream=True, verify=False, timeout=60)
                response.raise_for_status()

                filepath.parent.mkdir(parents=True, exist_ok=True)
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                # Track PDF downloads separately
                if filepath.suffix.lower() == '.pdf':
                    self.stats['pdf_downloaded'] += 1
                    print(f"    [OK] Downloaded PDF: {filepath.name}")
                else:
                    self.stats['downloaded'] += 1
                    print(f"    [OK] Downloaded: {filepath.name}")
                return True

            except requests.RequestException as e:
                print(f"    [RETRY] Download attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(3 ** (attempt + 1) + random.uniform(1.0, 2.0))
                else:
                    print(f"    [FAIL] Could not download after {max_retries} attempts")
                    self.stats['failed'] += 1
                    return False

    def fetch_all_tables(self) -> List[Dict]:
        """
        Fetch all tables from the API using pagination.

        Returns:
            List of all table entries
        """
        print("=" * 70)
        print("Fetching All Census Tables")
        print("=" * 70)

        all_tables = []
        offset = 0

        # First, get the total count
        first_batch = self.get_api_data(offset=0, limit=10)
        if not first_batch:
            print("ERROR: Could not connect to API")
            return []

        total_tables = first_batch.get('found', 0)
        self.stats['total_tables'] = total_tables

        print(f"Total tables available: {total_tables}")
        print(f"Fetching in batches of {self.batch_size}...")
        print("-" * 70)

        while offset < total_tables:
            batch = self.get_api_data(offset=offset)
            if not batch or not batch.get('data'):
                print(f"ERROR: Failed to fetch batch at offset {offset}")
                break

            tables = batch['data']
            all_tables.extend(tables)

            progress = ((offset + len(tables)) / total_tables) * 100
            print(f"  Fetched {offset + len(tables)}/{total_tables} tables ({progress:.1f}%)")

            offset += len(tables)

            # Safety check to prevent infinite loops
            if len(tables) == 0:
                break

        print(f"\nSuccessfully fetched {len(all_tables)} tables")
        return all_tables

    def process_and_download(self, tables: List[Dict], skip_confirm: bool = False):
        """
        Process tables and download files (spreadsheets and PDFs).
        Handles both direct downloads and state-level sub-tables (items).

        Args:
            tables: List of table entries from API
            skip_confirm: Skip confirmation prompt
        """
        print("\n" + "=" * 70)
        print("Processing Tables for Downloads")
        print("=" * 70)

        # Build a complete list of all downloadable entries:
        # 1. Tables with direct links
        # 2. Tables with items (state-level sub-tables)
        all_download_entries = []

        for table in tables:
            has_direct_links = bool(table.get('links'))
            has_items = bool(table.get('items'))

            if has_direct_links:
                all_download_entries.append({
                    'table': table,
                    'source': 'direct',
                    'sub_table': None,
                })
            elif has_items:
                for item in table['items']:
                    if item.get('links'):
                        all_download_entries.append({
                            'table': table,
                            'source': 'item',
                            'sub_table': item,
                        })

        total_direct = sum(1 for e in all_download_entries if e['source'] == 'direct')
        total_items = sum(1 for e in all_download_entries if e['source'] == 'item')
        total_files = len(all_download_entries)

        self.stats['files_with_links'] = total_files
        print(f"Direct table downloads: {total_direct}")
        print(f"State-level sub-table downloads: {total_items}")
        print(f"Total files to download: {total_files}")

        if not all_download_entries:
            print("No downloadable files found!")
            return

        years = sorted(set(
            e['table'].get('census_year', 'unknown') for e in all_download_entries
        ))
        print(f"\nYears with data: {', '.join(str(y) for y in years)}")
        print("-" * 70)

        if not skip_confirm:
            confirm = input("\nProceed with downloading all files? (y/n): ")
            if confirm.lower() != 'y':
                print("Download cancelled.")
                return

        self.stats['start_time'] = datetime.now()

        for idx, entry in enumerate(all_download_entries, 1):
            table = entry['table']
            sub_table = entry['sub_table']

            year = table.get('census_year', 'unknown')
            table_id = table.get('table_id', 'unknown')
            title = table.get('title', '')[:60]

            # Choose which links to use
            links_source = sub_table if sub_table else table
            available_links = links_source.get('links', [])

            # For display, show state name if it's a sub-table
            state_info = ""
            if sub_table and sub_table.get('state_name'):
                state_info = f" [{sub_table['state_name']}]"

            print(f"\n[{idx}/{total_files}] {table_id}{state_info} ({year})")
            print(f"  {title}...")

            # Find the best format to download
            spreadsheet_links = []
            pdf_links = []

            for link in available_links:
                fmt = link.get('format', '').lower()
                if fmt in ('xlsx', 'xls', 'csv'):
                    spreadsheet_links.append(link)
                elif fmt == 'pdf':
                    pdf_links.append(link)

            # Prefer spreadsheets, fall back to PDF
            links_to_download = spreadsheet_links if spreadsheet_links else pdf_links

            if not links_to_download:
                print(f"    [SKIP] No downloadable formats found")
                continue

            for link in links_to_download:
                file_path = self.organize_file_path(table, link, sub_table)
                self.download_file(link['link'], file_path)

        self.stats['end_time'] = datetime.now()

    def print_summary(self):
        """Print download summary."""
        print("\n" + "=" * 70)
        print("DOWNLOAD SUMMARY")
        print("=" * 70)

        duration = self.stats['end_time'] - self.stats['start_time'] if self.stats['end_time'] else None

        print(f"Total tables discovered: {self.stats['total_tables']}")
        print(f"Files with download links: {self.stats['files_with_links']}")
        print(f"Successfully downloaded (spreadsheets): {self.stats['downloaded']}")
        print(f"Successfully downloaded (PDFs): {self.stats['pdf_downloaded']}")
        print(f"Total downloaded: {self.stats['downloaded'] + self.stats['pdf_downloaded']}")
        print(f"Skipped (already exists): {self.stats['skipped']}")
        print(f"Failed: {self.stats['failed']}")

        if duration:
            print(f"\nDuration: {duration}")

        print(f"\nFiles saved to: {self.output_dir.absolute()}")
        print("=" * 70)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Ethical scraper for Indian Census data"
    )
    parser.add_argument(
        '-o', '--output',
        default='census_data',
        help='Output directory for downloaded files (default: census_data)'
    )
    parser.add_argument(
        '-b', '--batch-size',
        type=int,
        default=50,
        help='Number of tables to fetch per API call (default: 50)'
    )
    parser.add_argument(
        '-y', '--yes',
        action='store_true',
        help='Skip confirmation prompt and download automatically'
    )

    args = parser.parse_args()

    scraper = EthicalCensusScraper(output_dir=args.output, batch_size=args.batch_size)

    # Fetch all tables
    tables = scraper.fetch_all_tables()

    if tables:
        # Process and download files
        scraper.process_and_download(tables, skip_confirm=args.yes)
        scraper.print_summary()
    else:
        print("ERROR: No tables found. Please check your internet connection and try again.")
        sys.exit(1)


if __name__ == "__main__":
    main()
