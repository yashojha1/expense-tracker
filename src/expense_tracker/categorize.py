"""Assign a category to a counterparty using config/categories.json.

Rules are checked in file order and the first keyword match wins, so narrow
rules (e.g. "AMAZON PAY IN UTILITY") must come before broad ones (e.g. "AMAZON").
"""
import json
import re
from functools import lru_cache

from .config import RULES_FILE

REVIEW_PERSON = "Transfers to people (review)"
FALLBACK = "Other / unclear"

_PERSON = re.compile(r"^(Mr |Mrs |Ms )?[A-Za-z]+( [A-Za-z]+){1,3}$")
_NOT_PERSON = re.compile(
    r"(LIMITED|PVT|PRIVATE|LTD|STORE|HOTEL|ENTERPRISE|MEDICAL|CLINIC|KITCHEN|CAFE|PIZZA|TRUST|RESORT|"
    r"DHABA|MART|FOODS|WELLNESS|SOLUTIONS|INTERNET|PARK|WATCH|DECOR|FOAM)",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _rules() -> list[dict]:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))["rules"]


def looks_like_person(name: str) -> bool:
    name = name.strip()
    return bool(_PERSON.match(name)) and not _NOT_PERSON.search(name)


def categorize(counterparty: str) -> str:
    upper = counterparty.upper()
    for rule in _rules():
        if any(keyword in upper for keyword in rule["keywords"]):
            return rule["category"]
    if looks_like_person(counterparty):
        return REVIEW_PERSON
    return FALLBACK
