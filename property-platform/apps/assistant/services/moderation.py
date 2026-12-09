"""Heuristic moderation helper: returns human-readable flags to help an admin review a listing."""

import re

from apps.listings.models import Listing

PHONE_RE = re.compile(r"(?:\+?\d[\s.-]?){8,}")


def review_listing(listing):
    flags = []
    if listing.price <= 0:
        flags.append("Price is zero.")
    if len(listing.description.strip()) < 40:
        flags.append("Very short description.")
    if PHONE_RE.search(listing.description):
        flags.append("Description contains a phone number (contact info should use the owner's channels).")
    if not listing.images.exists():
        flags.append("No photos.")
    if Listing.objects.filter(owner=listing.owner, title__iexact=listing.title).exclude(pk=listing.pk).exists():
        flags.append("Another listing by this owner has the same title.")
    if listing.address:
        duplicate_address = (
            Listing.objects.filter(
                category=listing.category,
                listing_type=listing.listing_type,
                city__iexact=listing.city,
                address__iexact=listing.address,
            )
            .exclude(pk=listing.pk)
            .exclude(owner=listing.owner)
        )
        if duplicate_address.exists():
            flags.append("Another owner has a similar listing at the same address (possible duplicate).")
    return flags
