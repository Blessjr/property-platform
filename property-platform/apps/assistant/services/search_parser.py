"""Natural-language search -> filter params understood by apps.listings.services.search.

Works out of the box with built-in rules (English + French). If ANTHROPIC_API_KEY is set,
Claude is tried first and its output is validated; any failure falls back to the rules.
"""

import json
import re
import unicodedata

from apps.listings.models import Listing

from .llm import ask_claude, load_prompt

CATEGORY_WORDS = {
    # Car spare parts are checked before CAR so "car spare parts" is not mis-read as a vehicle.
    "CAR_SPARE_PARTS": ["spare part", "spare parts", "car part", "car parts", "auto part", "auto parts", "accessory", "accessories", "part number"],
    "HOUSE": ["house", "houses", "villa", "villas", "maison", "maisons", "duplex", "bungalow", "home"],
    "APARTMENT": ["apartment", "apartments", "flat", "flats", "studio", "appartement", "appartements", "apt"],
    "LAND": ["land", "plot", "plots", "terrain", "terrains", "parcel", "lot"],
    "MOTORCYCLE": ["motorcycle", "motorbike", "scooter", "moto", "motorcycles", "motorbikes"],
    "SUV": ["suv", "4x4", "off-road", "crossover"],
    "CAR": ["car", "cars", "vehicle", "voiture", "voitures", "pickup", "truck", "toyota", "honda", "mercedes", "bmw"],
    "COMMERCIAL": ["shop", "office", "commercial", "warehouse", "boutique", "bureau", "store"],
}
RENT_WORDS = ["rent", "rental", "renting", "to let", "lease", "louer", "location", "a louer"]
SALE_WORDS = ["buy", "sale", "sell", "purchase", "vendre", "vente", "achat", "acheter", "a vendre"]
MAX_RE = re.compile(r"(?:under|below|less than|max(?:imum)?|up to|moins de|jusqu'a|<)\s*(\d[\d\s.,]*)\s*(k|m|million|millions|mille)?\b")
MIN_RE = re.compile(r"(?:over|above|more than|at least|min(?:imum)?|plus de|a partir de|>)\s*(\d[\d\s.,]*)\s*(k|m|million|millions|mille)?\b")
BED_RE = re.compile(r"(\d+)\s*(?:\+\s*)?(?:bed|beds|bedroom|bedrooms|br|chambre|chambres)\b")
UNITS = {"k": 1_000, "mille": 1_000, "m": 1_000_000, "million": 1_000_000, "millions": 1_000_000}


def _fold(text):
    """Lowercase and strip accents so 'Yaoundé' == 'yaounde'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def _has_word(text, words):
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def _amount(number, unit):
    try:
        value = float(re.sub(r"[\s,]", "", number).strip("."))
    except ValueError:
        return None
    return int(value * UNITS.get(unit or "", 1))


def known_cities():
    return list(Listing.objects.published().order_by().values_list("city", flat=True).distinct())


def match_city(text, cities=None):
    folded = _fold(text)
    for city in sorted(cities if cities is not None else known_cities(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(_fold(city))}\b", folded):
            return city
    return None


def parse_with_rules(text):
    folded = _fold(text)
    filters = {}

    for category, words in CATEGORY_WORDS.items():
        if _has_word(folded, words):
            filters["category"] = category
            break
    if _has_word(folded, RENT_WORDS):
        filters["type"] = "RENT"
    elif _has_word(folded, SALE_WORDS):
        filters["type"] = "SALE"
    if city := match_city(text):
        filters["city"] = city
    if m := MAX_RE.search(folded):
        if (amount := _amount(m.group(1), m.group(2))) is not None:
            filters["max_price"] = amount
    if m := MIN_RE.search(folded):
        if (amount := _amount(m.group(1), m.group(2))) is not None:
            filters["min_price"] = amount
    if m := BED_RE.search(folded):
        filters["min_bedrooms"] = int(m.group(1))
    if not filters:  # nothing understood: plain keyword search
        filters["q"] = text.strip()
    return filters


def _sanitize(data):
    """Never trust model output: keep known keys with valid values only."""
    clean = {}
    if data.get("category") in Listing.Category.values:
        clean["category"] = data["category"]
    if data.get("type") in Listing.Type.values:
        clean["type"] = data["type"]
    if isinstance(data.get("city"), str) and data["city"].strip():
        clean["city"] = match_city(data["city"]) or data["city"].strip()[:100]
    for key in ("min_price", "max_price"):
        if isinstance(data.get(key), (int, float)) and not isinstance(data.get(key), bool) and data[key] >= 0:
            clean[key] = data[key]
    if isinstance(data.get("min_bedrooms"), int) and 0 < data["min_bedrooms"] <= 50:
        clean["min_bedrooms"] = data["min_bedrooms"]
    return clean


def parse_with_claude(text):
    raw = ask_claude(load_prompt("search_parser.txt"), text, max_tokens=300)
    if not raw:
        return None
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return _sanitize(data) if isinstance(data, dict) else None


def parse_query(text):
    """Return {'filters': {...}, 'engine': 'claude'|'rules'}."""
    text = (text or "").strip()[:300]
    if not text:
        return {"filters": {}, "engine": "rules"}
    filters = parse_with_claude(text)
    if filters:
        return {"filters": filters, "engine": "claude"}
    return {"filters": parse_with_rules(text), "engine": "rules"}
