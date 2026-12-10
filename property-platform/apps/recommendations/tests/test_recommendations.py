from decimal import Decimal

import pytest

from apps.listings.models import Favorite
from apps.recommendations.services import recommend


@pytest.mark.django_db
def test_recommendations_from_favorites_and_category(owner, client_user, make_listing):
    fav = make_listing(owner=owner, title="Fav", category="CAR", city="Dubai", price=Decimal("100"))
    Favorite.objects.create(user=client_user, listing=fav)
    make_listing(owner=owner, title="Match", category="CAR", city="Dubai", price=Decimal("100"))
    make_listing(owner=owner, title="Other", category="LAND", city="Sharjah", price=Decimal("100"))
    recs = recommend(user=client_user, limit=8)
    titles = [l.title for l in recs]
    assert "Match" in titles or "Match" in [l.title for l in recs]
    assert recs[0].category == "CAR" or any(l.category == "CAR" for l in recs)


@pytest.mark.django_db
def test_recommendations_seed_featured_when_cold_start(owner, make_listing):
    make_listing(owner=owner, title="Featured", featured=True)
    recs = recommend(user=None, limit=4)
    assert recs
