"""Public property search by listing details, location text, and price."""
from decimal import Decimal, InvalidOperation

from django.db.models import Q

from apps.core.countries import country_choices
from apps.listings.models import Listing

SORTS = {
    "newest": ("-featured", "-created_at"),
    "price_asc": ("price",),
    "price_desc": ("-price",),
}
COUNTRY_CODES = {code for code, _ in country_choices()}


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def filter_listings(params, base=None):
    """Return a queryset matching GET-style filters, published listings by default."""
    qs = base if base is not None else Listing.objects.published()
    qs = qs.select_related("owner__owner_profile").prefetch_related("images")

    if (value := params.get("category")) in Listing.Category.values:
        qs = qs.filter(category=value)
    if (value := params.get("type")) in Listing.Type.values:
        qs = qs.filter(listing_type=value)
    if (value := (params.get("country") or "").strip().upper()) in COUNTRY_CODES:
        qs = qs.filter(country=value)
    if value := (params.get("city") or "").strip():
        qs = qs.filter(Q(city__icontains=value) | Q(region__icontains=value))
    if value := (params.get("q") or "").strip():
        countries = [code for code, name in country_choices() if value.casefold() in name.casefold()]
        qs = qs.filter(
            Q(title__icontains=value)
            | Q(description__icontains=value)
            | Q(address__icontains=value)
            | Q(city__icontains=value)
            | Q(region__icontains=value)
            | Q(country__in=countries)
        )
    if (value := _decimal(params.get("min_price"))) is not None:
        qs = qs.filter(price__gte=value)
    if (value := _decimal(params.get("max_price"))) is not None:
        qs = qs.filter(price__lte=value)
    if (value := _int(params.get("min_bedrooms"))) is not None:
        qs = qs.filter(attributes__bedrooms__gte=value)

    return qs.order_by(*SORTS.get(params.get("sort"), SORTS["newest"]))


def search(params, limit=200, base=None):
    """Run filtered property search and return a bounded list."""
    return list(filter_listings(params, base=base)[:limit])
