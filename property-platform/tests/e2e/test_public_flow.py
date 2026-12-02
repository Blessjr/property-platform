"""End-to-end flows through the public site (Django test client)."""
import pytest
from django.core import mail
from django.urls import reverse

from apps.inquiries.models import Inquiry
from apps.listings.models import Favorite, Listing
from apps.social.models import SocialLink


@pytest.mark.django_db
def test_home_page_renders_search_and_property_results(client, make_listing):
    make_listing(title="Visible home", city="Douala", address="Akwa")
    res = client.get(reverse("listings:home"), {"city": "Douala"})
    html = res.content.decode()
    assert res.status_code == 200
    for hook in ('name="city"', 'name="type"', 'name="category"', 'id="ai-search-form"', "Visible home"):
        assert hook in html
    assert "data-property-map" in html
    assert "Use my location" in html
    assert "leaflet.css" in html.lower()


def test_detail_shows_location_text_and_social_buttons(client, owner, make_listing):
    SocialLink.objects.create(owner=owner.owner_profile, platform="WHATSAPP", value="+237655001122")
    SocialLink.objects.create(owner=owner.owner_profile, platform="INSTAGRAM", value="@agency")
    listing = make_listing()
    html = client.get(listing.get_absolute_url()).content.decode()
    assert "wa.me/237655001122" in html and "instagram.com/agency" in html
    assert listing.city in html and "detail-map" not in html
    listing.refresh_from_db()
    assert listing.views == 1


@pytest.mark.django_db
def test_listing_address_is_hidden_from_public_but_available_to_owner(client, owner, make_listing):
    listing = make_listing(address="Private Lane 12", city="Douala")
    public_page = client.get(listing.get_absolute_url()).content.decode()
    assert "Douala" in public_page and "Private Lane 12" not in public_page

    client.force_login(owner)
    owner_page = client.get(listing.get_absolute_url()).content.decode()
    assert "Private Lane 12" in owner_page


def test_unpublished_listing_is_404_for_public_but_visible_to_owner(client, owner, make_listing):
    listing = make_listing(status="PENDING_REVIEW")
    assert client.get(listing.get_absolute_url()).status_code == 404
    client.force_login(owner)
    assert client.get(listing.get_absolute_url()).status_code == 200


def test_inquiry_is_saved_and_owner_emailed(client, make_listing):
    listing = make_listing()
    res = client.post(reverse("inquiries:send", args=[listing.pk]),
                      {"name": "Jo", "contact": "jo@x.com", "message": "Is it available?"})
    assert res.status_code == 302
    assert Inquiry.objects.get().listing == listing
    assert len(mail.outbox) == 1 and "Is it available?" in mail.outbox[0].body


def test_favorites_toggle(client, client_user, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    client.post(reverse("listings:favorite", args=[listing.pk]))
    assert Favorite.objects.count() == 1
    assert listing.title in client.get(reverse("listings:favorites")).content.decode()
    client.post(reverse("listings:favorite", args=[listing.pk]))
    assert Favorite.objects.count() == 0


def test_assistant_search_endpoint(client, make_listing):
    make_listing(city="Douala")
    data = client.get(reverse("assistant:search"), {"q": "house for sale in Douala"}).json()
    assert data["filters"]["city"] == "Douala" and data["filters"]["type"] == "SALE"


@pytest.mark.django_db
def test_404_page_is_custom(client):
    res = client.get("/does-not-exist/")
    assert res.status_code == 404 and "couldn't find" in res.content.decode()


def test_full_owner_to_client_journey(client, make_user, png_file):
    """Owner publishes a listing immediately -> client finds it by city search."""
    owner = make_user("seller", "OWNER")
    client.force_login(owner)
    client.post(reverse("dashboard:owner_listing_create"), {
        "title": "Terrain Odza", "description": "Flat plot of 500 m2 with a land title, easy access.",
        "category": "LAND", "listing_type": "SALE", "price": "8000000", "currency": "XAF",
        "address": "Odza", "city": "Yaoundé", "country": "CM", "area_m2": "500",
        "action": "publish", "images": [png_file()],
    })
    listing = Listing.objects.get(title="Terrain Odza")
    assert listing.status == Listing.Status.PUBLISHED
    client.logout()

    results = client.get(reverse("listings:list"), {"city": "Yaoundé"}).content.decode()
    assert "Terrain Odza" in results and "Odza" in results
