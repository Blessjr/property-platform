from decimal import Decimal

import pytest

from apps.listings.services.search import search


def make(owner, **kw):
    from apps.listings.models import Listing

    data = dict(
        owner=owner,
        title="X",
        description="x",
        category="CAR",
        listing_type="SALE",
        status="PUBLISHED",
        price=Decimal("100"),
        city="Dubai",
    )
    data.update(kw)
    return Listing.objects.create(**data)


@pytest.mark.django_db
def test_category_and_lifecycle(owner):
    make(owner, title="V", category="VILLA")
    make(owner, title="T", category="TRUCK")
    make(owner, title="S", category="SHOP")
    make(owner, title="P", category="PENTHOUSE")
    assert len(search({"category": "VILLA"})) == 1
    assert len(search({"category": "TRUCK"})) == 1
    assert len(search({"category": "SHOP"})) == 1
    assert len(search({"category": "PENTHOUSE"})) == 1


@pytest.mark.django_db
def test_attribute_filters(owner):
    make(
        owner,
        title="Electric auto",
        category="CAR",
        attributes={"transmission": "AUTOMATIC", "fuel_type": "ELECTRIC", "year": 2023, "mileage": 1000, "condition": "NEW"},
    )
    make(
        owner,
        title="Diesel manual",
        category="CAR",
        attributes={"transmission": "MANUAL", "fuel_type": "DIESEL", "year": 2018, "mileage": 80000, "condition": "USED"},
    )
    assert len(search({"transmission": "AUTOMATIC"})) == 1
    assert len(search({"fuel_type": "ELECTRIC"})) == 1
    assert len(search({"year_min": "2020"})) == 1
    assert len(search({"mileage_max": "5000"})) == 1
    assert len(search({"condition": "NEW"})) == 1
    assert len(search({"year_max": "2019"})) == 1


@pytest.mark.django_db
def test_part_number_land_furnished(owner):
    make(owner, title="Brake", category="CAR_SPARE_PARTS", attributes={"part_number": "BP-1234-X"})
    make(owner, title="Plot", category="LAND", attributes={"land_use": "AGRICULTURAL"})
    make(owner, title="Flat", category="APARTMENT", attributes={"furnished": "YES"})
    assert len(search({"part_number": "BP-1234"})) == 1
    assert len(search({"land_use": "AGRICULTURAL"})) == 1
    assert len(search({"furnished": "YES"})) == 1
