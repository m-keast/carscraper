"""Edmunds.

NOTE: the URL path and the page parameter below are from memory and UNVERIFIED. Apply your filters
on edmunds.com, copy the real URL, and adjust SEARCH_PATH / PAGE_PARAM / EXTRA_PARAMS. Price,
mileage and year limits are enforced after scraping by export.apply_limits() either way.
"""
import re
from typing import Optional
from urllib.parse import quote

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from .base import Source
from ..models import Listing, Query
from ..utils import to_int, split_title, parse_distance
from .. import config

BASE = "https://www.edmunds.com"
SEARCH_PATH = "/inventory/srp.html"      # unverified
PAGE_PARAM = "pagenumber"                # unverified
MIN_PRICE = 0                            # Edmunds takes ranges: price=min-max, mileage=min-max
MIN_MILES = 0
EXTRA_PARAMS = ""                      # e.g. "&sort=price%3Aasc" or price/mileage params you find


class Edmunds(Source):
    name = "Edmunds"
    tile_selector = "div.usurp-inventory-card"
    paginated = True

    def build_url(self, query: Query, page: int = 1) -> str:
        makes, models = [], []
        for n in query.models:
            make, model = config.MODEL_CATALOG[n].edmunds
            if make not in makes:
                makes.append(make)
            models.append(f"{make}|{model}")
        make_q = quote(",".join(makes), safe="")       # ',' -> %2C
        model_q = quote(",".join(models), safe="")     # '|' -> %7C
        url = (
            f"{BASE}{SEARCH_PATH}?inventorytype=used%2Ccpo&make={make_q}"
            f"&mileage={MIN_MILES}-{query.max_miles}&model={model_q}"
            f"&price={MIN_PRICE}-{query.max_price}&radius={query.radius}"
            f"&year={query.min_year}-*&zip={query.zip_code}{EXTRA_PARAMS}"
        )
        if page > 1:
            url += f"&{PAGE_PARAM}={page}"
        return url

    def parse_tile(self, tile) -> Optional[Listing]:
        try:
            link_el = tile.find_element(By.CSS_SELECTOR, "a[href*='/vin/']")
        except NoSuchElementException:
            return None                                 # ad / promo card
        href = link_el.get_attribute("href") or ""
        m = re.search(r"/vin/([A-Za-z0-9]+)", href)
        vin = m.group(1) if m else ""
        url = href.split("?")[0]
        if url.startswith("/"):
            url = BASE + url

        try:
            title = tile.find_element(
                By.CSS_SELECTOR, "h2 div.fw-bold").get_attribute("textContent").strip()
        except NoSuchElementException:
            title = (link_el.get_attribute("aria-label") or "").strip()
        year, make, model = split_title(title)

        try:
            price = to_int(tile.find_element(
                By.CSS_SELECTOR, "span.heading-3").get_attribute("textContent"))
        except NoSuchElementException:
            price = None
        try:
            miles = to_int(tile.find_element(
                By.XPATH, ".//span[@aria-label='Car Mileage']/following-sibling::span"
            ).get_attribute("textContent"))
        except NoSuchElementException:
            miles = None

        # Hidden details block: "Located in Laconia, NH / 60 miles away from Portland, ME"
        location, distance = "", None
        try:
            info = tile.find_element(
                By.CSS_SELECTOR, "details.view-more p.small.fw-bold").get_attribute("textContent")
            lm = re.search(r"Located in\s*(.+?)\s*/", info)
            location = lm.group(1) if lm else ""
            distance = parse_distance(info)
        except NoSuchElementException:
            pass
        if distance is None:
            try:
                distance = parse_distance(tile.find_element(
                    By.XPATH, ".//span[@aria-label='Dealer Location']/following-sibling::span"
                ).get_attribute("textContent"))
            except NoSuchElementException:
                pass

        return Listing(
            source=self.name, listing_id=vin or url, url=url, title=title,
            make=make, model=model, year=year, price=price, miles=miles, vin=vin,
            location=location, distance=distance,
        )
