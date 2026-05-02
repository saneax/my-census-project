# Indian Census Data Scraper

An ethical, polite web scraper for downloading Indian Census data from censusindia.gov.in.

## Features

- **Ethical Scraping**: Uses random delays (1.5-4 seconds) between requests to be polite to the server
- **Official API**: Uses the official Census API instead of HTML scraping
- **Organized Storage**: Files are organized by year, series, and table ID
- **Error Handling**: Includes retry logic for failed requests
- **Progress Tracking**: Shows detailed progress during download
- **Resume Support**: Skips already downloaded files

## Requirements

- Python 3.7+
- Dependencies listed in `requirements.txt`

## Installation

1. Create a virtual environment (recommended):
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Basic usage:
```bash
python census_scraper.py
```

With custom output directory:
```bash
python census_scraper.py -o my_census_data
```

With custom batch size (number of tables fetched per API call):
```bash
python census_scraper.py -b 100
```

Skip confirmation prompt and download automatically:
```bash
python census_scraper.py -y
```

## Testing

Run the smoke-test suite (tests API connectivity and file path logic without downloading files):
```bash
python test_scraper.py
```

## Output Structure

Downloaded files are organized as:
```
census_data/
├── 2011/
│   ├── Age/
│   │   └── PC11_A16/
│   │       └── A-16_Age_Group_by_Sex.xlsx
│   ├── Area_households_and_populations/
│   │   └── PC11_A01/
│   │       └── A-01_Number_of_villages_towns_households.xlsx
│   └── ...
├── 2001/
│   └── ...
└── 1991/
    └── ...
```

Tables with state-level sub-data create files named after each state inside the table directory:
```
census_data/2011/Age/PC11_C13/
    Andhra Pradesh.xls
    Bihar.xls
    India.xls
    ...
```

## API Details

The scraper uses the official Census API:
- **Base URL**: `https://censusindia.gov.in/nada/index.php/api/tables/data/global/census_tables/{limit}/{offset}/`
- **Total Tables**: 779 (as of data retrieval)
- **Supported Years**: 2011, 2001, 1991
- **Series Categories**: Age, Area, Education, Migration, Religion, etc.

## Ethical Considerations

This scraper:
1. Uses random delays between requests (1.5-4 seconds)
2. Includes retry logic with exponential backoff
3. Respects existing files (doesn't re-download)
4. Uses realistic browser headers
5. Follows proper session management

## Notes

- The site uses self-signed SSL certificates, so certificate verification is disabled
- Some tables may not have downloadable files
- Download speed depends on the polite delays and network conditions

## License

This tool is for educational and research purposes. Please respect the terms of service of censusindia.gov.in.
