"""Professional listing-image management shared across dashboards.

Used by owner and platform-admin (Website Admin / Superadmin) workspaces to
reorder photos, choose a cover image, set alt text, and delete images. All
operations are scoped to listings the user may manage.
"""

from __future__ import annotations

from django.core.exceptions import PermissionDenied

from apps.listings.models import Listing, ListingImage


def can_manage_listing(user, listing) -> bool:
    return user.is_authenticated and (user.is_platform_admin or listing.owner_id == user.pk)


def require_manage(user, listing):
    if not can_manage_listing(user, listing):
        raise PermissionDenied("You cannot manage images for this listing.")


def _ordered(listing) -> list[ListingImage]:
    return list(listing.images.all().order_by("position", "id"))


def resequence(listing) -> None:
    """Re-number `position` 0..n-1 in current order."""
    images = _ordered(listing)
    for index, image in enumerate(images):
        if image.position != index:
            image.position = index
            image.save(update_fields=["position"])


def set_cover(listing, image_pk) -> None:
    """Make `image_pk` the cover (position 0); keep others ordered."""
    images = _ordered(listing)
    chosen = next((img for img in images if img.pk == int(image_pk)), None)
    if chosen is None:
        return
    reordered = [chosen] + [img for img in images if img.pk != chosen.pk]
    for index, image in enumerate(reordered):
        image.position = index
        image.save(update_fields=["position"])


def move(listing, image_pk, direction: str) -> None:
    """Move an image up (-1) or down (+1) one slot; re-sequence."""
    images = _ordered(listing)
    ids = [img.pk for img in images]
    try:
        idx = ids.index(int(image_pk))
    except ValueError:
        return
    delta = -1 if direction in ("up", "left", "previous") else 1
    new_idx = max(0, min(len(images) - 1, idx + delta))
    if new_idx == idx:
        return
    images[idx], images[new_idx] = images[new_idx], images[idx]
    for index, image in enumerate(images):
        image.position = index
        image.save(update_fields=["position"])


def set_alt_text(image: ListingImage, alt_text: str) -> None:
    image.alt_text = (alt_text or "").strip()[:255]
    image.save(update_fields=["alt_text"])


def delete_image(image: ListingImage) -> None:
    listing = image.listing
    image.image.delete(save=False)
    image.delete()
    resequence(listing)


def safe_managed_listing(user, listing_pk) -> Listing:
    listing = Listing.objects.filter(pk=listing_pk).first()
    if listing is None:
        raise PermissionDenied("Listing not found.")
    require_manage(user, listing)
    return listing


def safe_managed_image(user, image_pk) -> ListingImage:
    image = ListingImage.objects.select_related("listing").filter(pk=image_pk).first()
    if image is None:
        raise PermissionDenied("Image not found.")
    require_manage(user, image.listing)
    return image
