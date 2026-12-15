"""Filter, dedupe, merge with the previous workbook, and write results."""
import os
from datetime import date, datetime

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config
from .models import Listing, Query

HEADERS = ["Listing", "Source", "Make", "Model", "Year", "Price", "Miles",
           "Location", "Distance (mi)", "Adjusted Cost", "Date Fetched", "Status", "Notes"]
WIDTHS = [42, 13, 10, 12, 7, 11, 11, 22, 13, 15, 13, 10, 45]


def apply_limits(listings, query: Query):
    """Drop listings over max_price / max_miles, under min_year, or for a model you didn't
    select (sites sometimes mix in 'similar' cars). Blank (None) values are kept."""
    norm = lambda s: "".join(ch for ch in (s or "").lower() if ch.isalnum())
    wanted = {norm(m) for m in query.models}
    kept = []
    for l in listings:
        if l.model and wanted and norm(l.model) not in wanted:
            continue
        if l.price is not None and l.price > query.max_price:
            continue
        if l.miles is not None and l.miles > query.max_miles:
            continue
        if l.year is not None and l.year < query.min_year:
            continue
        kept.append(l)
    return kept


def _rank(source):
    order = config.SOURCE_PRIORITY
    return order.index(source) if source in order else len(order)


def dedupe(listings):
    """Remove duplicates across sources. Two listings are the same car if their VINs match
    OR their (year, make, model, miles) match. The one from the higher-priority source
    (config.SOURCE_PRIORITY) is kept; the choice is the same every run, so the
    NEW/GONE tracking doesn't flip-flop."""
    kept, by_vin, by_fuzzy = [], set(), set()
    for l in sorted(listings, key=lambda l: _rank(l.source)):      # stable sort
        vk, fk = l.vin_key(), l.fuzzy_key()
        if (vk and vk in by_vin) or (fk and fk in by_fuzzy):
            continue
        kept.append(l)
        if vk:
            by_vin.add(vk)
        if fk:
            by_fuzzy.add(fk)
    return kept


# ---------------------------------------------------------------- previous workbook
def _int(v):
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _datestr(v):
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m-%d")
    return str(v).strip() if v else ""


def read_xlsx(path: str):
    """Load a workbook previously written by write_xlsx() back into Listings ([] if none)."""
    if not os.path.exists(path):
        return []
    ws = load_workbook(path).active
    idx = {c.value: i for i, c in enumerate(ws[1]) if c.value}
    out = []
    for row in ws.iter_rows(min_row=2):
        vals = [c.value for c in row]
        if not any(vals):
            continue
        get = lambda h: vals[idx[h]] if h in idx else None
        link = row[idx["Listing"]].hyperlink
        url = (link.target if link is not None else "") or ""
        if not url:
            continue                                  # can't match it to a scraped listing
        out.append(Listing(
            source=get("Source") or "", listing_id=url, url=url, title=get("Listing") or "",
            make=get("Make") or "", model=get("Model") or "", year=_int(get("Year")),
            price=_int(get("Price")), miles=_int(get("Miles")),
            location=get("Location") or "", distance=_int(get("Distance (mi)")),
            date_fetched=_datestr(get("Date Fetched")), status=get("Status") or "",
            notes=str(get("Notes") or ""),
        ))
    return out


def merge_with_existing(fresh, existing, ok_sources, today: str = None):
    """Combine this run's listings with the previous workbook's rows.

    Matched on (source, url):
      new listing            -> NEW,     date_fetched = today
      price changed          -> UPDATED, date_fetched = today  (stays NEW if it was NEW today)
      back after being GONE  -> UPDATED, date_fetched = today
      unchanged              -> status cleared, date_fetched kept
      missing this run       -> GONE if its source scraped successfully, else left as it was
    NEW/UPDATED only survive for rows changed today, so re-running the same day keeps them.
    """
    today = today or date.today().isoformat()
    old = {(l.source, l.url): l for l in existing}
    merged, seen = [], set()

    for l in fresh:
        key = (l.source, l.url)
        seen.add(key)
        prev = old.get(key)
        if prev is not None:
            l.notes = prev.notes                      # keep hand-typed notes
        if prev is None:
            l.status, l.date_fetched = "NEW", today
        elif prev.status == "GONE":
            l.status, l.date_fetched = "UPDATED", today
        elif prev.price != l.price:
            was_new_today = prev.status == "NEW" and prev.date_fetched == today
            l.status, l.date_fetched = ("NEW" if was_new_today else "UPDATED"), today
        else:
            l.date_fetched = prev.date_fetched
            l.status = prev.status if prev.date_fetched == today else ""
        merged.append(l)

    for key, prev in old.items():
        if key in seen:
            continue
        if prev.source in ok_sources:
            prev.status = "GONE"
        elif prev.date_fetched != today and prev.status != "GONE":
            prev.status = ""
        merged.append(prev)
    return merged


# ---------------------------------------------------------------- writing
_FILLS = {
    "NEW": PatternFill("solid", fgColor="C6EFCE"),
    "UPDATED": PatternFill("solid", fgColor="FFEB9C"),
}


def write_xlsx(listings, path: str):
    """Write a workbook sorted by adjusted cost (GONE rows last) with real hyperlinks."""
    rows = sorted(listings, key=lambda l: (l.status == "GONE", l.adjusted_cost is None,
                                           l.adjusted_cost or 0))

    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    ws.append(HEADERS)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center")

    link_font = Font(color="0563C1", underline="single")
    gone_font = Font(color="808080", italic=True)
    clean_font = Font(bold = True)
    for r, l in enumerate(rows, start=2):
        ws.append([l.title, l.source, l.make, l.model, l.year, l.price, l.miles,
                   l.location, l.distance, l.adjusted_cost, l.date_fetched, l.status, l.notes])
        cell = ws.cell(row=r, column=1)
        cell.hyperlink = l.url
        cell.font = link_font
        ws.cell(row=r, column=6).number_format = "$#,##0"
        ws.cell(row=r, column=7).number_format = "#,##0"
        ws.cell(row=r, column=10).number_format = "$#,##0"
        if l.status in _FILLS:
            for c in ws[r]:
                c.fill = _FILLS[l.status]
        elif l.status == "GONE":
            for c in ws[r][1:]:
                c.font = gone_font
        if l.notes[:5] == "Clean":
            for c in ws[r][1:]:
                c.font = clean_font

    for i, w in enumerate(WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)
