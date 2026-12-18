"""Static settings: model catalog (per-site IDs) and scoring constants."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelInfo:
    make: str                 # display make, e.g. "Toyota"
    name: str                 # display model, e.g. "RAV4"
    autotempest: str          # make_model slug
    cargurus: tuple           # (make_id, model_id)
    edmunds: tuple            # (make_slug, model_slug)


MODEL_CATALOG = {
    "RAV4":      ModelInfo("Toyota", "RAV4",      "toyota_rav4",      ("m7",  "d306"),  ("toyota", "rav4")),
    "CR-V":      ModelInfo("Honda",  "CR-V",      "honda_crv",        ("m6",  "d589"),  ("honda",  "cr-v")),
    "CX-5":      ModelInfo("Mazda",  "CX-5",      "mazda_cx5",        ("m42", "d2133"), ("mazda",  "cx-5")),
    "Forester":  ModelInfo("Subaru", "Forester",  "subaru_forester",  ("m53", "d374"),  ("subaru", "forester")),   # autotempest slug unverified
    "Outback":   ModelInfo("Subaru", "Outback",   "subaru_outback",   ("m53", "d380"),  ("subaru", "outback")),
    "Crosstrek": ModelInfo("Subaru", "Crosstrek", "subaru_crosstrek", ("m53", "d2387"), ("subaru", "crosstrek")), # autotempest slug unverified
}

# ---- Scoring: adjusted = price + MILE_COST*miles - YEAR_VALUE*(year-BASE_YEAR) + MODEL_ADJUSTMENT[model]
MILE_COST = 0.12
YEAR_VALUE = 1250
BASE_YEAR = 2010
MIN_ADJUSTED_COST = 10000      # rows scoring below this are dropped (likely bad data)
MAX_ADJUSTED_COST = 16000      # rows scoring above this are dropped

# Workbook styling: rows whose Notes start with CLEAN_NOTE_PREFIX (any case) are bold black;
# everything else uses the lighter DEFAULT_TEXT_COLOR so the clean ones stand out.
CLEAN_NOTE_PREFIX = "clean"
DEFAULT_TEXT_COLOR = "A6A6A6"

# When the same car appears on several sources, keep the one from the earliest source here.
SOURCE_PRIORITY = ["CarGurus", "Edmunds", "AutoTempest"]

# Positive = worse expected reliability/resale. Judgment calls; tune freely.
MODEL_ADJUSTMENT = {
    "RAV4": -500,
    "CR-V": 0,
    "Crosstrek": 250,
    "Forester": 250,
    "Outback": 500,
    "CX-5": 1500,
}
