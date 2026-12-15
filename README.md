# Car Scraper

A desktop tool that searches multiple used-car sites for the models you care about, merges the results into one Excel workbook, scores each listing with an "adjusted cost," and tracks what's new, changed, or gone between runs.

<!-- Replace with a screenshot of the UI -->
<img width="410" height="466" alt="image" src="https://github.com/user-attachments/assets/a3a8828b-6110-4030-87da-832b90ec8a02" />
<img width="545" height="533" alt="image" src="https://github.com/user-attachments/assets/f32ff280-9668-4742-bfe4-0552cfd409bb" />




## Features

- **Multiple sources:** AutoTempest, CarGurus, and Edmunds, selectable from the UI
- **Custom search:** zip, radius, max price, max miles, min year, pages per source, and which models to search
- **One workbook:** results from all sources are filtered, de-duplicated, and written to a single `.xlsx` with clickable listing links
- **Adjusted cost:** ranks cars by price plus penalties for mileage and age, with a per-model reliability/resale adjustment
- **Change tracking:** each run is merged into the existing workbook
  - `NEW` for newly found listings
  - `UPDATED` for price changes (or listings that reappear)
  - `GONE` for listings no longer found
- **Notes column:** type your own notes in the workbook; they persist between runs
- **Location and distance** for each listing (where the site provides it)

## Requirements

- Python 3.9+
- Google Chrome installed (Selenium downloads the matching driver automatically)

```
pip install -r requirements.txt
```

## Usage

**GUI**

```
python main.py
```

Choose your sources, models, and limits, pick an output file, and click **Run**. Results open in Excel when finished.

**Command line**

```
python main.py --cli
```

Edit the `Query(...)` values in `run_cli()` in `main.py` to change the search.

**Standalone .exe**

```
build_exe.bat
```

Produces `dist\carscraper.exe`. Chrome still needs to be installed on the machine running it.

## How the workbook works

The output (default `carscraper_results.xlsx` in the working directory) has these columns:

| Column | Description |
|---|---|
| Listing | Title, hyperlinked to the listing |
| Source | Site the listing came from |
| Make, Model, Year | Parsed from the listing |
| Price, Miles | As listed |
| Location, Distance (mi) | Seller location and distance from your zip, when available |
| Adjusted Cost | See below |
| Date Fetched | Date the listing was first found or last changed |
| Status | `NEW`, `UPDATED`, `GONE`, or blank |
| Notes | Yours; never overwritten |

Rows are sorted by adjusted cost (lowest first), with `GONE` rows at the bottom. Re-running reads the existing workbook, so keep using the same file. Close it in Excel before running, or the program will save a timestamped copy instead.

Notes and tracking are matched by source and listing URL, and rows are identified by the hyperlink in the Listing column, so don't remove it.

## Adjusted cost

```
adjusted = price + 0.12 × miles − 1250 × (year − 2010) + model adjustment
```

The model adjustment is a judgment call for expected reliability and resale value (negative is better). Defaults:

| Model | Adjustment |
|---|---|
| RAV4 | −500 |
| CR-V | 0 |
| Crosstrek | +250 |
| Forester | +250 |
| Outback | +500 |
| CX-5 | +1500 |

All constants live in `carscraper/config.py`, including `MIN_ADJUSTED_COST`, below which rows are dropped as likely bad data.

## Project structure

```
main.py                    entry point (GUI, or --cli)
carscraper/
  config.py                model catalog (per-site IDs), scoring constants
  models.py                Query and Listing dataclasses
  runner.py                sources -> filter -> dedupe -> merge -> score -> export
  scoring.py               adjusted cost
  export.py                limits, dedupe, merge with existing workbook, xlsx writer
  driver.py                Selenium setup and scrolling helper
  utils.py                 parsing helpers
  sources/                 one class per site (base.py defines the interface)
  ui/app.py                Tkinter interface
```

### Adding a source

1. Create `carscraper/sources/yoursite.py` with a subclass of `Source` that implements `build_url()` and `parse_tile()`.
2. Register it in `carscraper/sources/__init__.py`.
3. Add any per-site model IDs to `MODEL_CATALOG` in `config.py`.

## Known limitations

- **Websites change.** Selectors and URL formats can break without notice. If a source returns nothing, its existing rows are not marked `GONE`.
- **Edmunds** URL path and paging parameter are unverified; adjust the constants at the top of `sources/edmunds.py`.
- **`GONE` means "not found in this run,"** not necessarily sold. Listings beyond your page limit or outside your filters also appear as `GONE`.
- CarGurus rarely shows distance for shipped listings, so that cell is often blank.
- Sites may block automated browsing. Use responsibly and check each site's terms of service before scraping.

## Disclaimer

For personal use. The adjusted-cost model is a rough heuristic, not financial advice. Always get a vehicle history report and a pre-purchase inspection.
