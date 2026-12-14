"""Small parsing helpers shared by the sources."""
import re

from . import config


def to_int(text):
    """'$14,731' -> 14731, '104,992 mi.' -> 104992, '' -> None."""
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


def parse_distance(text):
    """'(35 mi. from 04103)' -> 35, '60 mi away' -> 60, '' -> None."""
    m = re.search(r"(\d[\d,]*)\s*mi", text or "", re.I)
    return int(m.group(1).replace(",", "")) if m else None


def split_title(title):
    """'Certified 2026 Toyota RAV4 XLE' -> (2026, 'Toyota', 'RAV4').

    The model is matched against config.MODEL_CATALOG names (so 'CX-50' is not mistaken
    for 'CX-5'); falls back to the first word after the make.
    """
    m = re.search(r"(\d{4})\s+(\S+)\s+(.+)$", title or "")
    if not m:
        return None, "", ""
    year, make, rest = int(m.group(1)), m.group(2), m.group(3).strip()
    for name in config.MODEL_CATALOG:
        if re.match(re.escape(name) + r"(?![A-Za-z0-9])", rest, re.I):
            return year, make, name
    return year, make, rest.split()[0]
