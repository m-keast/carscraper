"""CarGurus."""
import re
from typing import Optional
from urllib.parse import quote

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from .base import Source
from ..models import Listing, Query
from ..utils import to_int, parse_distance
from .. import config

BASE = "https://www.cargurus.com"


class CarGurus(Source):
    name = "CarGurus"
    tile_selector = '[data-testid="srp-listing-tile"]'
    load_more_xpath = "//button[contains(translate(., 'SHOWMORE', 'showmore'), 'show more')]"  # unverified
    paginated = True

    def build_url(self, query: Query, page: int = 1) -> str:
        parts, seen = [], set()
        for n in query.models:
            make, model = config.MODEL_CATALOG[n].cargurus
            if make not in seen:             # bare make once
                parts.append(make)
                seen.add(make)
            parts.append(f"{make}/{model}")
        paths = quote(",".join(parts), safe="")
        # startYear is from memory (unverified); export.apply_limits enforces min_year anyway.
        return (
            f"{BASE}/search?zip={query.zip_code}&maxPrice={query.max_price}&startYear={query.min_year}"
            f"&dealRatings={query.deal_ratings}&distance={query.radius}"
            f"&sortDirection=ASC&sortType=DEAL_SCORE&makeModelTrimPaths={paths}"
            f"&nonShippableBaseline=10&maxMileage={query.max_miles}"
            f"&srpVariation=DEFAULT_SEARCH&sourceContext=carGurusHomePageModel&page={page}"
        )

    @staticmethod
    def _dl_value(tile, label):
        """Read a value from the visually hidden <dl>, e.g. label='Make'."""
        dts = tile.find_elements(By.CSS_SELECTOR, "dl dt")
        dds = tile.find_elements(By.CSS_SELECTOR, "dl dd")
        for dt, dd in zip(dts, dds):
            if dt.get_attribute("textContent").strip().rstrip(":").lower() == label.lower():
                return dd.get_attribute("textContent").strip()
        return ""

    def parse_tile(self, tile) -> Optional[Listing]:
        link_el = tile.find_element(By.CSS_SELECTOR, '[data-testid="tile-link"]')
        href = link_el.get_attribute("href") or ""
        m = re.search(r"/details/(\d+)", href)
        listing_id = m.group(1) if m else href
        url = f"{BASE}/details/{listing_id}" if m else href

        title = (link_el.get_attribute("aria-label") or "").strip()
        if not title:
            title = tile.find_element(
                By.CSS_SELECTOR, '[data-testid="srp-listing-blade-title"]'
            ).get_attribute("textContent").strip()

        try:
            price = to_int(tile.find_element(
                By.CSS_SELECTOR, '[data-testid="srp-tile-price"]').get_attribute("textContent"))
        except NoSuchElementException:
            price = None

        miles_txt = self._dl_value(tile, "Mileage")
        if not miles_txt:
            try:
                miles_txt = tile.find_element(
                    By.CSS_SELECTOR, '[data-testid="srp-tile-mileage"]'
                ).get_attribute("textContent")
            except NoSuchElementException:
                miles_txt = ""

        location, distance = self._location(tile)

        return Listing(
            source=self.name, listing_id=listing_id, url=url, title=title,
            make=self._dl_value(tile, "Make"),
            model=self._dl_value(tile, "Model"),
            year=to_int(self._dl_value(tile, "Year")),
            price=price, miles=to_int(miles_txt),
            vin=self._dl_value(tile, "VIN"),
            location=location, distance=distance,
        )

    @staticmethod
    def _location(tile):
        """('Naugatuck, CT', None). Shipped listings say 'Home delivery from <city>' and show
        no distance; local ones may show one (unverified), which parse_distance picks up."""
        lines = []
        for sel in ('[data-testid="LocationSection-firstLine"]',
                    '[data-testid="LocationSection-secondLine"]'):
            try:
                lines.append(tile.find_element(By.CSS_SELECTOR, sel)
                             .get_attribute("textContent").strip())
            except NoSuchElementException:
                pass
        first = lines[0] if lines else ""
        location = re.sub(r"^(home\s+)?delivery from\s*", "", first, flags=re.I)
        return location, parse_distance(" ".join(lines))
