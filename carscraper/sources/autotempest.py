"""AutoTempest (aggregates AutoByTel, CarGurus, Cars.com, ...)."""
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from .base import Source
from ..models import Listing, Query
from ..utils import to_int, split_title, parse_distance
from .. import config


class AutoTempest(Source):
    name = "AutoTempest"
    tile_selector = "section.search-result"
    # one results page that streams in from several sources; click any 'load more' buttons
    load_more_xpath = (
        "//button[contains(translate(., 'LOADMORESHW', 'loadmoreshw'), 'load more')"
        " or contains(translate(., 'LOADMORESHW', 'loadmoreshw'), 'show more')]"
        " | //a[contains(translate(., 'LOADMORESHW', 'loadmoreshw'), 'load more')]"
    )
    paginated = False
    initial_wait = 6.0

    def build_url(self, query: Query, page: int = 1) -> str:
        make_model = "*".join(config.MODEL_CATALOG[m].autotempest for m in query.models)
        return (
            f"https://www.autotempest.com/results?make_model={make_model}"
            f"&maxmiles={query.max_miles}&maxprice={query.max_price}"
            f"&minyear={query.min_year}&radius={query.radius}&zip={query.zip_code}"
        )

    def parse_tile(self, tile) -> Optional[Listing]:
        listing_id = tile.get_attribute("data-listing-id")
        link_el = tile.find_element(By.CSS_SELECTOR, "a.listing-link.source-link")
        href = link_el.get_attribute("href") or ""
        if href.startswith("//"):
            href = "https:" + href
        title = (link_el.get_attribute("textContent") or "").strip()
        year, make, model = split_title(title)

        try:
            price = to_int(tile.find_element(
                By.CSS_SELECTOR, ".label--price").get_attribute("textContent"))
        except NoSuchElementException:
            price = None
        try:
            miles = to_int(tile.find_element(
                By.CSS_SELECTOR, "span.mileage").get_attribute("textContent"))
        except NoSuchElementException:
            miles = None

        try:
            location = tile.find_element(
                By.CSS_SELECTOR, "span.city").get_attribute("textContent").strip()
        except NoSuchElementException:
            location = ""
        try:
            distance = parse_distance(tile.find_element(
                By.CSS_SELECTOR, "span.distance").get_attribute("textContent"))
        except NoSuchElementException:
            distance = None

        return Listing(
            source=self.name, listing_id=listing_id or href, url=href, title=title,
            make=make, model=model, year=year, price=price, miles=miles,
            location=location, distance=distance,
        )
