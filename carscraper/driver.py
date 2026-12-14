"""Selenium driver factory + shared page helpers."""
import time

from selenium import webdriver
from selenium.webdriver.common.by import By


def make_driver(headless: bool = False):
    """Create and return a Chrome WebDriver (Selenium Manager fetches chromedriver)."""
    opts = webdriver.ChromeOptions()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1400,1000")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=opts)


def scroll_until_stable(driver, tile_selector: str, max_rounds: int = 30,
                        load_more_xpath: str = ""):
    """Scroll to bottom (and click any 'load more' button matching load_more_xpath)
    until the tile count stops growing. Shared by all sources."""
    last, stalls = -1, 0
    for _ in range(max_rounds):
        n = len(driver.find_elements(By.CSS_SELECTOR, tile_selector))
        if n == last:
            stalls += 1
            if stalls >= 3:
                break
        else:
            stalls = 0
        last = n

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)
        if load_more_xpath:
            for b in driver.find_elements(By.XPATH, load_more_xpath):
                try:
                    if b.is_displayed():
                        driver.execute_script("arguments[0].click();", b)
                        time.sleep(1.5)
                except Exception:
                    pass
