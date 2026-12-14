"""Adjusted-cost calculation, shared by all sources."""
from .models import Listing
from . import config


def adjusted_cost(listing: Listing):
    """Return the adjusted cost (int), or None if price/year/miles is missing.

    price + MILE_COST*miles - YEAR_VALUE*(year - BASE_YEAR) + MODEL_ADJUSTMENT.get(model, 0)
    """
    if None in (listing.price, listing.year, listing.miles):
        return None
    return round(
        listing.price
        + config.MILE_COST * listing.miles
        - config.YEAR_VALUE * (listing.year - config.BASE_YEAR)
        + config.MODEL_ADJUSTMENT.get(listing.model, 0)
    )


def score_all(listings):
    """Set .adjusted_cost on every listing in place and return the list."""
    for l in listings:
        l.adjusted_cost = adjusted_cost(l)
    return listings
