"""Plain data objects shared by every layer."""
import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Query:
    """What the user asked for (filled in by the UI or CLI)."""
    zip_code: str
    radius: int = 50
    max_price: int = 16000
    max_miles: int = 110000
    min_year: int = 2014
    models: list = field(default_factory=list)    # keys of config.MODEL_CATALOG
    sources: list = field(default_factory=list)   # keys of sources.SOURCES
    max_pages: int = 3
    deal_ratings: str = "GREAT_PRICE"             # CarGurus only; ignored elsewhere
    output_path: str = "carscraper_results.xlsx"


@dataclass
class Listing:
    """One car, normalized across sources."""
    source: str                    # "AutoTempest", "CarGurus", ...
    listing_id: str                # source-specific id (or VIN if available)
    url: str
    title: str
    make: str = ""
    model: str = ""
    year: Optional[int] = None
    price: Optional[int] = None
    miles: Optional[int] = None
    vin: str = ""
    location: str = ""                    # e.g. "Oxford, ME"
    distance: Optional[int] = None        # miles from the search zip
    adjusted_cost: Optional[int] = None   # filled in by scoring.py
    date_fetched: str = ""                # ISO date the listing was new or last changed
    status: str = ""                      # "NEW", "UPDATED", "GONE" or ""
    notes: str = ""                       # typed by hand in the workbook; carried over between runs

    def vin_key(self):
        """VIN (upper-case) or '' when the source doesn't show one."""
        return self.vin.strip().upper() if self.vin else ""

    def fuzzy_key(self):
        """(year, make, model, miles) for matching listings across sites that lack a VIN.
        Price is left out on purpose: sites can differ slightly (fees, shipping).
        None when year or miles is unknown, so it can't match anything."""
        if self.year is None or self.miles is None:
            return None
        norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
        return (self.year, norm(self.make), norm(self.model), self.miles)
