"""Interface every scraping source implements."""
import time
from abc import ABC, abstractmethod
from typing import Optional

from selenium.webdriver.common.by import By

from ..driver import scroll_until_stable
from ..models import Listing, Query


class Source(ABC):
    name: str = ""                 # shown in the UI checkbox list
    tile_selector: str = ""        # CSS selector for one listing card
    load_more_xpath: str = ""      # optional 'load more' button locator
    paginated: bool = True         # True if results use a page param; False = one page + scroll
    initial_wait: float = 4.0      # seconds to let the page render after driver.get()

    # ---- must implement -------------------------------------------------
    @abstractmethod
    def build_url(self, query: Query, page: int = 1) -> str:
        """Return the search URL for this query and page number."""

    @abstractmethod
    def parse_tile(self, tile) -> Optional[Listing]:
        """Turn one Selenium element into a Listing (or None to skip, e.g. sponsored/non-listing)."""

    # ---- shared template ------------------------------------------------
    def scrape(self, driver, query: Query, log=print, stop_event=None) -> list:
        """Load pages 1..max_pages, parse every tile, return a list of Listing.

        Stops early when a page yields no new listings or stop_event is set.
        """
        results = {}
        pages = query.max_pages if self.paginated else 1
        for page in range(1, pages + 1):
            if stop_event is not None and stop_event.is_set():
                break
            url = self.build_url(query, page)
            log(f"{self.name} page {page}: {url}")
            driver.get(url)
            time.sleep(self.initial_wait)
            scroll_until_stable(driver, self.tile_selector,
                                load_more_xpath=self.load_more_xpath)

            tiles = driver.find_elements(By.CSS_SELECTOR, self.tile_selector)
            new = 0
            for t in tiles:
                try:
                    listing = self.parse_tile(t)
                except Exception as e:
                    log(f"  skipped a tile: {str(e).splitlines()[0]}")
                    continue
                if listing and listing.listing_id not in results:
                    results[listing.listing_id] = listing
                    new += 1
            log(f"  {len(tiles)} tiles, {new} new")
            if new == 0:                 # past the last page
                break
        return list(results.values())
