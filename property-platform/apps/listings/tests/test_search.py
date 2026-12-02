import pytest

from apps.listings.services.search import search


@pytest.fixture
def spots(make_listing):
    yaounde = make_listing(title="Yaoundé centre")
    near = make_listing(title="Bastos", city="Yaoundé", address="Bastos")
    douala = make_listing(title="Douala", city="Douala")
    draft = make_listing(title="Hidden draft", status="DRAFT")
    return yaounde, near, douala, draft


def test_only_published_listings_are_returned(spots):
    titles = {l.title for l in search({})}
    assert "Hidden draft" not in titles and len(titles) == 3


def test_garbage_params_never_crash(spots):
    params = {"min_price": "abc", "max_price": "NaN", "min_bedrooms": "x", "category": "BOAT"}
    assert len(search(params)) == 3


def test_attribute_and_price_filters(make_listing):
    make_listing(title="Big", price=500000, attributes={"bedrooms": 4})
    make_listing(title="Small", price=80000, attributes={"bedrooms": 1})
    assert [l.title for l in search({"min_bedrooms": "3"})] == ["Big"]
    assert [l.title for l in search({"max_price": "100000"})] == ["Small"]
    assert [l.title for l in search({"sort": "price_asc"})] == ["Small", "Big"]


def test_text_and_city_filters(make_listing):
    make_listing(title="Cosy studio", description="near the university", city="Douala")
    make_listing(title="Villa")
    assert [l.title for l in search({"q": "UNIVERSITY"})] == ["Cosy studio"]
    assert [l.title for l in search({"city": "douala"})] == ["Cosy studio"]
    assert [l.title for l in search({"city": "oua"})] == ["Cosy studio"]


def test_country_filter_and_country_name_search(make_listing):
    make_listing(title="Yaoundé home", country="CM")
    make_listing(title="New York apartment", country="US")

    assert [listing.title for listing in search({"country": "us"})] == ["New York apartment"]
    assert [listing.title for listing in search({"q": "United States"})] == ["New York apartment"]
