import pytest

from apps.assistant.services.description_writer import fallback_description
from apps.assistant.services.moderation import review_listing
from apps.assistant.services.search_parser import _sanitize, parse_query


@pytest.fixture
def cities(make_listing):
    make_listing(city="Yaoundé")
    make_listing(city="Douala")


def test_english_query(cities):
    f = parse_query("3 bedroom house to rent in Yaounde under 300k")["filters"]
    assert f == {"category": "HOUSE", "type": "RENT", "city": "Yaoundé", "max_price": 300000, "min_bedrooms": 3}


def test_french_query_with_accents(cities):
    f = parse_query("appartement à louer à Douala moins de 150 000")["filters"]
    assert f["category"] == "APARTMENT" and f["type"] == "RENT" and f["city"] == "Douala" and f["max_price"] == 150000


def test_location_phrase_and_million(cities):
    f = parse_query("land for sale in Douala over 1.5m")["filters"]
    assert f["category"] == "LAND" and f["type"] == "SALE" and f["city"] == "Douala" and f["min_price"] == 1_500_000


def test_unknown_text_falls_back_to_keyword(cities):
    assert parse_query("swimming pool")["filters"] == {"q": "swimming pool"}


def test_empty_query():
    assert parse_query("   ")["filters"] == {}


def test_llm_output_is_sanitized():
    dirty = {"category": "DROP TABLE", "type": "RENT", "max_price": "lots", "min_bedrooms": 999, "evil": 1}
    assert _sanitize(dirty) == {"type": "RENT"}


def test_description_fallback_uses_only_given_facts():
    text = fallback_description({"category": "HOUSE", "listing_type": "SALE", "city": "Douala", "bedrooms": "3"})
    assert "3 bedrooms" in text and "Douala" in text and "pool" not in text.lower()


def test_moderation_flags(make_listing):
    listing = make_listing(price=0, description="Call 677 00 11 22 now")
    flags = " ".join(review_listing(listing))
    assert "Price is zero" in flags and "phone number" in flags and "No photos" in flags
