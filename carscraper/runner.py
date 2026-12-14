"""Orchestration: query -> sources -> merge -> score -> export."""
import os
from datetime import datetime

from .models import Query
from .sources import SOURCES
from .driver import make_driver
from . import config, export, scoring


def run(query: Query, log=print, stop_event=None, headless: bool = False) -> str:
    """Run every selected source, merge with the existing workbook, and write it back.

    log        callable(str) used for progress messages (UI passes its own)
    stop_event threading.Event; check .is_set() between pages/sources to cancel
    Returns the output path.
    """
    if not query.sources:
        raise ValueError("No sources selected")
    if not query.models:
        raise ValueError("No models selected")

    all_listings, ok_sources = [], set()
    driver = make_driver(headless)
    try:
        for name in query.sources:
            if stop_event is not None and stop_event.is_set():
                log("Stopped.")
                break
            log(f"--- {name} ---")
            try:
                found = SOURCES[name]().scrape(driver, query, log, stop_event)
                log(f"{name}: {len(found)} listings")
                all_listings += found
                if found:                    # 0 results = probably blocked, so don't trust it
                    ok_sources.add(name)     # enough to mark missing rows as GONE
                else:
                    log(f"{name}: no listings found; its existing rows won't be marked GONE")
            except Exception as e:           # one bad source must not kill the run
                log(f"{name} failed: {e}")
    finally:
        driver.quit()

    listings = export.apply_limits(all_listings, query)
    log(f"{len(all_listings) - len(listings)} dropped by price/miles/year limits")
    deduped = export.dedupe(listings)
    log(f"{len(listings) - len(deduped)} duplicates removed")

    try:
        existing = export.read_xlsx(query.output_path)
        log(f"Read {len(existing)} rows from the existing workbook")
    except Exception as e:
        existing = []
        log(f"Could not read existing workbook ({e}); starting fresh")

    merged = export.merge_with_existing(deduped, existing, ok_sources)
    scoring.score_all(merged)
    # adjusted_cost only exists after scoring, so this filter has to run here
    before = len(merged)
    merged = [l for l in merged
              if l.adjusted_cost is None or l.adjusted_cost >= config.MIN_ADJUSTED_COST]
    log(f"{before - len(merged)} dropped for adjusted cost under ${config.MIN_ADJUSTED_COST:,}")
    counts = {s: sum(1 for l in merged if l.status == s) for s in ("NEW", "UPDATED", "GONE")}
    log(f"NEW {counts['NEW']}, UPDATED {counts['UPDATED']}, GONE {counts['GONE']}")

    path = query.output_path
    try:
        export.write_xlsx(merged, path)
    except PermissionError:                  # workbook is open in Excel
        base, ext = os.path.splitext(path)
        path = f"{base}_{datetime.now():%H%M%S}{ext or '.xlsx'}"
        export.write_xlsx(merged, path)
        log(f"Original is open in Excel; saved to {path} instead")
    log(f"Wrote {len(merged)} rows to {path}")
    return path
