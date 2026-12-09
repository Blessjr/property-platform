from decimal import Decimal

import pytest
from django.urls import reverse

from apps.listings.models import Listing, SavedSearch
from apps.listings.services.matching import check_matching_alerts
from apps.listings.services.suggestions import recently_viewed, record_recently_viewed, search_suggestions
from apps.notifications.models import Notification


def make_listing(owner, **kw):
    data = dict(
        owner=owner,
        title="Brake pad",
        description="Brake pads.",
        category="CAR_SPARE_PARTS",
        listing_type="SALE",
        status="PUBLISHED",
        price=Decimal("50"),
        currency="AED",
        city="Dubai",
    )
    data.update(kw)
    return Listing.objects.create(**data)


@pytest.mark.django_db
def test_saved_search_crud(client, client_user):
    client.force_login(client_user)
    r = client.post(reverse("listings:save_search"), {"name": "Dubai cars", "querystring": "category=CAR&city=Dubai"})
    assert r.status_code == 302
    s = SavedSearch.objects.get(user=client_user, name="Dubai cars")
    assert s.querystring == "category=CAR&city=Dubai"
    r = client.get(reverse("listings:saved_searches"))
    assert b"Dubai cars" in r.content
    r = client.post(reverse("listings:delete_saved_search", args=[s.pk]))
    assert SavedSearch.objects.count() == 0


@pytest.mark.django_db
def test_matching_alerts(owner, client_user):
    s = SavedSearch.objects.create(user=client_user, name="Brakes", filters={"category": "CAR_SPARE_PARTS"}, notify=True)
    make_listing(owner, title="Brake pad set")
    make_listing(owner, title="Battery", category="CAR", price=Decimal("100"))
    sent = check_matching_alerts(only_new=False)
    assert sent == 1
    n = Notification.objects.filter(user=client_user).get()
    assert "Brake pad set" in n.body
    s.refresh_from_db()
    assert s.last_matched_at is not None


@pytest.mark.django_db
def test_search_suggestions(owner):
    make_listing(owner, title="Corolla brake pad", city="Dubai")
    out = search_suggestions("brake")
    assert any("brake" in t.lower() for t in out["suggestions"])


@pytest.mark.django_db
def test_recently_viewed(rf, owner):
    listing = make_listing(owner)
    req = rf.get("/")
    req.session = {}
    record_recently_viewed(req, listing.pk)
    ids = recently_viewed(req)
    assert listing in ids
