#!/usr/bin/env python3
"""
Test script for the Census scraper.
Fetches a small sample of tables without downloading files.
"""

import sys
import json
import urllib3

# Add the project directory to path
sys.path.insert(0, '/home/sanjaupa/shelf/learning/ai/my-census-project')

from census_scraper import EthicalCensusScraper

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def test_api_connection():
    """Test if we can connect to the API."""
    print("Testing API connection...")
    scraper = EthicalCensusScraper(batch_size=10)

    # Fetch first batch
    data = scraper.get_api_data(offset=0, limit=10)

    if data:
        print("✓ API connection successful!")
        print(f"  Total tables available: {data.get('found', 0)}")
        print(f"  Tables in this batch: {len(data.get('data', []))}")

        # Show sample data
        if data.get('data'):
            print("\nSample table:")
            table = data['data'][0]
            print(f"  ID: {table.get('table_id')}")
            print(f"  Title: {table.get('title', '')[:60]}...")
            print(f"  Year: {table.get('census_year')}")
            print(f"  Links: {len(table.get('links', []))}")

            if table.get('links'):
                print(f"  Download URL: {table['links'][0]['link'][:60]}...")

        return True
    else:
        print("✗ API connection failed!")
        return False

def test_file_organization():
    """Test file path organization."""
    print("\nTesting file organization...")

    sample_table = {
        'table_id': 'PC11_A01',
        'title': 'A-01: Number of villages, towns, households, population and area - 2011',
        'census_year': 2011,
        'series': [{'series_id': 2, 'series_title': 'Area, households and populations'}],
        'state_name': '',
        'links': [{'format': 'xlsx', 'link': 'https://example.com/file.xlsx'}]
    }

    scraper = EthicalCensusScraper(batch_size=10)
    filepath = scraper.organize_file_path(sample_table, sample_table['links'][0])

    print(f"✓ File path organized as: {filepath}")
    expected_parts = ['census_data', '2011', 'Area_households_and_populations', 'PC11_A01']
    actual_parts = str(filepath).split('/')[:4]

    if actual_parts == expected_parts:
        print("  Path structure is correct!")
        return True
    else:
        print(f"  Expected: {expected_parts}")
        print(f"  Got: {actual_parts}")
        return False

def main():
    """Run all tests."""
    print("=" * 60)
    print("Census Scraper Test Suite")
    print("=" * 60)
    print()

    tests = [
        ("API Connection", test_api_connection),
        ("File Organization", test_file_organization),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"✗ {name} raised an exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    print("\n" + "=" * 60)
    print("Test Results")
    print("=" * 60)

    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"  {name}: {status}")

    all_passed = all(r[1] for r in results)
    print("\n" + ("All tests passed!" if all_passed else "Some tests failed!"))

    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
