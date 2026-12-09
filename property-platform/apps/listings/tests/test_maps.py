import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_public_map_uses_approximate_pins_and_only_published_listings(client, make_listing):
    located = make_listing(
        title="Located home",
        latitude=3.848123,
        longitude=11.502345,
        address="Private street 12",
    )
    make_listing(
        title="Unlocated home",
        latitude=None,
        longitude=None,
    )
    make_listing(
        title="Draft home",
        status="DRAFT",
        latitude=4.123456,
        longitude=12.654321,
    )

    detail = client.get(located.get_absolute_url())
    assert detail.status_code == 200
    assert detail.context["map_properties"] == [
        {
            "id": located.pk,
            "latitude": 3.85,
            "longitude": 11.5,
            "title": "Located home",
            "city": located.city,
            "price": "100,000 AED",
            "url": located.get_absolute_url(),
        }
    ]
    assert b"Private street 12" not in detail.content

    browse = client.get(reverse("listings:list"))
    assert [item["title"] for item in browse.context["map_properties"]] == ["Located home"]


@pytest.mark.django_db
def test_explicit_exact_location_sharing_discloses_exact_pin_and_address(client, make_listing):
    listing = make_listing(
        latitude=3.848123,
        longitude=11.502345,
        address="Shared street 5",
        exact_location_public=True,
    )

    response = client.get(listing.get_absolute_url())

    assert response.context["map_properties"][0]["latitude"] == 3.848123
    assert response.context["map_properties"][0]["longitude"] == 11.502345
    assert b"Shared street 5" in response.content


@pytest.mark.django_db
def test_owner_can_see_exact_pin_for_own_listing_but_not_others(client, owner, other_owner, make_listing):
    own = make_listing(owner=owner, latitude=3.848123, longitude=11.502345)
    other = make_listing(owner=other_owner, latitude=4.123456, longitude=12.654321)
    client.force_login(owner)

    own_response = client.get(own.get_absolute_url())
    other_response = client.get(other.get_absolute_url())

    assert own_response.context["map_properties"][0]["latitude"] == 3.848123
    assert other_response.context["map_properties"][0]["latitude"] == 4.12


@pytest.mark.django_db
def test_owner_listing_form_saves_map_pin_and_rejects_partial_coordinates(client, owner):
    from apps.listings.models import Listing

    data = {
        "title": "Nice flat",
        "description": "A bright two bedroom flat close to the market.",
        "category": "APARTMENT",
        "listing_type": "RENT",
        "price": "150000",
        "currency": "XAF",
        "rent_period": "month",
        "address": "Rue 1",
        "city": "Yaoundé",
        "region": "Centre",
        "country": "CM",
        "bedrooms": "2",
        "action": "draft",
    }
    client.force_login(owner)
    response = client.post(
        reverse("dashboard:owner_listing_create"),
        {**data, "latitude": "3.848123", "longitude": "11.502345"},
    )

    assert response.status_code == 302
    listing = Listing.objects.get(title="Nice flat")
    assert listing.latitude == pytest.approx(3.848123)
    assert listing.longitude == pytest.approx(11.502345)
    assert not listing.exact_location_public

    invalid = client.post(
        reverse("dashboard:owner_listing_create"),
        {**data, "title": "Missing longitude", "latitude": "3.84", "longitude": ""},
    )
    assert invalid.status_code == 200
    assert Listing.objects.count() == 1
