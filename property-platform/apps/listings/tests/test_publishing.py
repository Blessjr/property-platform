import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from apps.listings.services import publishing


def test_owner_can_publish_listing_without_moderation(make_listing, owner):
    listing = make_listing(status="DRAFT")
    publishing.change_status(listing, "publish", owner)
    assert listing.status == "PUBLISHED"


def test_admin_approves_and_rejects(make_listing, admin_user):
    listing = make_listing(status="PENDING_REVIEW")
    publishing.change_status(listing, "approve", admin_user)
    assert listing.status == "PUBLISHED"
    publishing.change_status(listing, "reject", admin_user)
    assert listing.status == "REJECTED"


def test_owner_publish_and_close(make_listing, owner):
    listing = make_listing(status="DRAFT")
    publishing.change_status(listing, "publish", owner)
    assert listing.status == "PUBLISHED"
    publishing.change_status(listing, "close", owner)
    assert listing.status == "CLOSED"


def test_owner_can_pause_and_republish_own_listing(make_listing, owner):
    listing = make_listing(owner=owner, status="PUBLISHED")
    publishing.change_status(listing, "unpublish", owner)
    assert listing.status == "DRAFT"
    publishing.change_status(listing, "publish", owner)
    assert listing.status == "PUBLISHED"


def test_invalid_transition(make_listing, owner):
    listing = make_listing(status="PUBLISHED")
    with pytest.raises(ValidationError):
        publishing.change_status(listing, "draft", owner)


def test_client_cannot_touch_listing(make_listing, client_user):
    listing = make_listing(status="DRAFT")
    with pytest.raises(PermissionDenied):
        publishing.change_status(listing, "publish", client_user)
