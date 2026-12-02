"""Listing lifecycle: draft -> published, with optional platform moderation."""
from django.core.exceptions import PermissionDenied, ValidationError

from apps.listings.models import Listing

S = Listing.Status

# action name -> target status
ACTIONS = {
    "draft": S.DRAFT,
    "publish": S.PUBLISHED,
    "submit": S.PUBLISHED,
    "approve": S.PUBLISHED,
    "reject": S.REJECTED,
    "unpublish": S.DRAFT,
    "close": S.CLOSED,
    "archive": S.ARCHIVED,
}

OWNER_TRANSITIONS = {
    S.DRAFT: {S.PUBLISHED, S.ARCHIVED},
    S.PENDING: {S.DRAFT, S.PUBLISHED},
    S.PUBLISHED: {S.PUBLISHED, S.CLOSED, S.ARCHIVED},
    S.REJECTED: {S.PUBLISHED, S.ARCHIVED},
    S.CLOSED: {S.ARCHIVED},
    S.ARCHIVED: {S.DRAFT},
}

ADMIN_ONLY_TRANSITIONS = {
    S.PENDING: {S.PUBLISHED, S.REJECTED},
    S.PUBLISHED: {S.REJECTED, S.PENDING},
    S.REJECTED: {S.PUBLISHED},
}


def allowed_targets(listing, user):
    targets = set(OWNER_TRANSITIONS.get(listing.status, set()))
    if user.is_platform_admin:
        targets |= ADMIN_ONLY_TRANSITIONS.get(listing.status, set())
    return targets


def change_status(listing, action, user):
    """Apply a lifecycle action, enforcing who may do what. Returns the listing."""
    if action not in ACTIONS:
        raise ValidationError("Unknown action.")
    if action == "unpublish" and listing.status != S.PUBLISHED:
        raise ValidationError("Only published listings can be unpublished.")
    target = ACTIONS[action]
    if not user.is_platform_admin and listing.owner_id != user.pk:
        raise PermissionDenied
    allowed = allowed_targets(listing, user)
    if action == "unpublish":
        allowed.add(S.DRAFT)
    if target not in allowed:
        raise ValidationError(f"Cannot move a listing from '{listing.get_status_display()}' via '{action}'.")
    listing.status = target
    listing.save(update_fields=["status", "updated_at"])
    return listing



