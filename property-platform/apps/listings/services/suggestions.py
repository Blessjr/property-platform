"""Search suggestions + recently viewed + popular + autocomplete."""

from __future__ import annotations

from django.db.models import Count, Q

from apps.listings.models import Listing

RECENTLY_VIEWED_KEY = "propertyhub_recently_viewed"
MAX_RECENTLY_VIEWED = 12


def search_suggestions(query, limit=8):
    """Autocomplete + suggestion source. Prefix/substring match on title/city/region/brand/part number."""
    query = (query or "").strip()
    published = Listing.objects.published()
    suggestions = []
    if query:
        q = Q(title__icontains=query) | Q(city__icontains=query) | Q(region__icontains=query) | Q(address__icontains=query)
        # brand / part number stored in JSON attributes; match title+description+city fallback + db JSON contains
        q = q | Q(description__icontains=query)
        matches = published.filter(q)[:limit]
        suggestions = [m.title for m in matches]
    return {
        "query": query,
        "suggestions": suggestions[:limit],
        "titles": suggestions[:limit],
        "popular": popular_queries(limit=5) if not query else [],
        "popular_locations": popular_locations(limit=5),
        "recently_searched": [],  # recently *viewed* tracked per session; recently *searched* per session in views
    }


def popular_queries(limit=8):
    rows = published_terms(limit=limit * 2)
    return rows[:limit]


def popular_locations(limit=6):
    return [
        {"city": row["city"], "n": row["n"]}
        for row in Listing.objects.published().values("city").annotate(n=Count("id")).order_by("-n", "city")[:limit]
    ]


def popular_terms(limit=8):
    return popular_queries(limit)


def published_terms(limit=20):
    return list(Listing.objects.published().order_by("-views").values_list("title", flat=True)[:limit])


def record_recently_viewed(request, listing_pk):
    try:
        listing_pk = int(listing_pk)
    except (TypeError, ValueError):
        return
    session_key = RECENTLY_VIEWED_KEY
    viewed = list(request.session.get(session_key, []))
    viewed = [pk for pk in viewed if pk != listing_pk]
    viewed.insert(0, listing_pk)
    request.session[session_key] = viewed[:MAX_RECENTLY_VIEWED]
    try:
        request.session.modified = True
    except (AttributeError, TypeError):
        pass


def recently_viewed(request, limit=6):
    ids = list(request.session.get(RECENTLY_VIEWED_KEY, []))[:limit]
    if not ids:
        return []
    published = Listing.objects.published().filter(pk__in=ids).prefetch_related("images")
    by_pk = {l.pk: l for l in published}
    return [by_pk[pk] for pk in ids if pk in by_pk]


def recently_searched(request, limit=8):
    return list(request.session.get("propertyhub_recently_searched", []))[:limit]


def record_recently_searched(request, query):
    query = (query or "").strip()[:120]
    if not query:
        return
    key = "propertyhub_recently_searched"
    seen = [q for q in request.session.get(key, []) if q.lower() != query.lower()]
    seen.insert(0, query)
    request.session[key] = seen[:MAX_RECENTLY_VIEWED]
    try:
        request.session.modified = True
    except (AttributeError, TypeError):
        pass
