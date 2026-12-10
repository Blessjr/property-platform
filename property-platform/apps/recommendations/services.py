"""Personalized recommendations from viewed/favorites/saved/inquiries/purchases + preferences. No private data shared."""

from __future__ import annotations

from collections import Counter

from apps.listings.models import Favorite, Listing


def _preferences(user, request=None, preferences=None):
    prefs = dict(preferences or {})
    if user and user.is_authenticated:
        # categories + locations from favorites + inquiries + purchases + saved searches
        fav_categories = list(Favorite.objects.filter(user=user).values_list("listing__category", flat=True)[:50])
        fav_cities = list(Favorite.objects.filter(user=user).values_list("listing__city", flat=True)[:50])
        if fav_categories:
            prefs.setdefault("categories", fav_categories)
        if fav_cities:
            prefs.setdefault("locations", fav_cities)
        try:
            from apps.inquiries.models import Inquiry

            inq_categories = list(Inquiry.objects.filter(client=user).values_list("listing__category", flat=True)[:50])
            inq_cities = list(Inquiry.objects.filter(client=user).values_list("listing__city", flat=True)[:50])
            prefs.setdefault("categories", []).extend(inq_categories)
            prefs.setdefault("locations", []).extend(inq_cities)
        except Exception:  # noqa: BLE001
            pass
        try:
            from apps.orders.models import OrderItem

            purchased_categories = list(OrderItem.objects.filter(order__client=user).values_list("listing__category", flat=True)[:50])
            prefs.setdefault("categories", []).extend(purchased_categories)
        except Exception:  # noqa: BLE001
            pass
        try:
            from apps.listings.models import SavedSearch

            for s in SavedSearch.objects.filter(user=user)[:20]:
                filters = s.filters or {}
                if filters.get("category"):
                    prefs.setdefault("categories", []).append(filters["category"])
                if filters.get("city"):
                    prefs.setdefault("locations", []).append(filters["city"])
                if filters.get("max_price"):
                    prefs.setdefault("budget", filters["max_price"])
        except Exception:  # noqa: BLE001
            pass
    return prefs


def recently_viewed_ids(request=None, user=None):
    ids = []
    if request is not None:
        ids = list(request.session.get("propertyhub_recently_viewed", []))[:20]
    return ids


def recommend(user=None, limit=8, request=None, preferences=None):
    """Return a ranked list of published `Listing`s for `user`, excluding already-viewed/favorited."""
    prefs = _preferences(user, request, preferences)
    categories = Counter(c for c in prefs.get("categories", []) if c)
    locations = Counter(l for l in prefs.get("locations", []) if l)
    budget = prefs.get("budget")

    published = Listing.objects.published().prefetch_related("images").exclude(pk__in=recently_viewed_ids(request, user))

    exclude_ids = []
    if user and user.is_authenticated:
        exclude_ids = list(Favorite.objects.filter(user=user).values_list("listing_id", flat=True))

    pool = list(published.exclude(pk__in=exclude_ids)[:500])

    # seed suggestions if nothing learned yet: featured + recent
    if not pool:
        return list(published[:limit])

    def score(listing):
        s = float(listing.views or 0) * 0.01 + (5 if listing.featured else 0)
        if listing.category in categories:
            s += categories[listing.category] * 3
        if listing.city and listing.city in locations:
            s += locations[listing.city] * 2
        for loc, n in locations.items():
            if loc and listing.city and loc.lower() in listing.city.lower():
                s += n
        if budget:
            try:
                if float(listing.price or 0) <= float(budget):
                    s += 3
            except (TypeError, ValueError):
                pass
        return s

    pool.sort(key=score, reverse=True)
    return pool[:limit]
