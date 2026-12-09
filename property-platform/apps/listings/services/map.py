def map_properties_for(listings, user=None):
    """Build map data without disclosing exact pins unless a listing permits it."""
    properties = []
    for listing in listings:
        if listing.latitude is None or listing.longitude is None:
            continue

        may_see_exact = listing.exact_location_public or (user and user.is_authenticated and (user.is_platform_admin or listing.owner_id == user.pk))
        precision = 6 if may_see_exact else 2
        properties.append(
            {
                "id": listing.pk,
                "latitude": round(listing.latitude, precision),
                "longitude": round(listing.longitude, precision),
                "title": listing.title,
                "city": listing.city,
                "price": f"{listing.price:,.0f} {listing.currency}",
                "url": listing.get_absolute_url(),
            }
        )
    return properties
