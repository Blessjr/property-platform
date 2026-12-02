"""Shared pytest fixtures."""
import io

import pytest


@pytest.fixture
def make_user(db):
    from apps.accounts.models import OwnerProfile, User

    def _make(username, role=User.Role.CLIENT, **kwargs):
        user = User.objects.create_user(username, email=f"{username}@example.com", password="pass12345!", role=role, **kwargs)
        if role == User.Role.OWNER:
            OwnerProfile.objects.create(user=user, display_name=username.title())
        return user

    return _make


@pytest.fixture
def owner(make_user):
    return make_user("owner1", "OWNER")


@pytest.fixture
def other_owner(make_user):
    return make_user("owner2", "OWNER")


@pytest.fixture
def client_user(make_user):
    return make_user("client1", "CLIENT")


@pytest.fixture
def website_admin(make_user):
    return make_user("website-admin", "WEBSITE_ADMIN")


@pytest.fixture
def admin_user(website_admin):
    return website_admin


@pytest.fixture
def platform_owner(make_user):
    user = make_user("platform-owner", "CLIENT", is_staff=True, is_superuser=True)
    return user


@pytest.fixture
def make_listing(db, owner):
    from apps.listings.models import Listing

    def _make(**kwargs):
        data = dict(
            owner=owner, title="Villa", description="A nice villa with a garden and parking space for two cars.",
            category="HOUSE", listing_type="RENT", status="PUBLISHED", price=100000,
            city="Yaoundé",
        )
        data.update(kwargs)
        return Listing.objects.create(**data)

    return _make


@pytest.fixture
def png_file():
    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    def _make(name="photo.png"):
        buf = io.BytesIO()
        Image.new("RGB", (20, 20), "green").save(buf, format="PNG")
        return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")

    return _make
