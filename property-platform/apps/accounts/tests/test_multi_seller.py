import pytest
from django.conf import settings
from django.urls import reverse

from apps.accounts.models import OwnerProfile, User


@pytest.mark.django_db
def test_single_owner_blocks_seller_registration(client, monkeypatch):
    monkeypatch.setattr(settings, "SINGLE_OWNER_MODE", True, raising=False)
    monkeypatch.setattr(settings, "MULTI_SELLER_MODE", False, raising=False)
    r = client.get(reverse("accounts:register_seller"))
    assert r.status_code == 403
    r = client.post(reverse("accounts:register_seller"), {})
    assert r.status_code == 403
    assert User.objects.filter(role=User.Role.OWNER).count() == 0


@pytest.mark.django_db
def test_multi_seller_public_seller_registration(client, monkeypatch):
    monkeypatch.setattr(settings, "SINGLE_OWNER_MODE", False, raising=False)
    monkeypatch.setattr(settings, "MULTI_SELLER_MODE", True, raising=False)
    payload = {
        "username": "seller1",
        "email": "seller1@example.com",
        "phone_region": "AE",
        "password1": "S3cret!Passw0rd",
        "password2": "S3cret!Passw0rd",
        "business_name": "Dubai Motors Parts",
        "business_registration": "DED-12345",
        "trade_license": "TL-98765",
    }
    r = client.post(reverse("accounts:register_seller"), payload)
    assert r.status_code == 302
    user = User.objects.get(username="seller1")
    assert user.role == User.Role.OWNER
    profile = OwnerProfile.objects.get(user=user)
    assert profile.business_name == "Dubai Motors Parts"
    assert profile.trade_license == "TL-98765"
    assert profile.verification_status == "PENDING"
    assert profile.display_name == "Dubai Motors Parts"


@pytest.mark.django_db
def test_public_registration_still_creates_client_in_multi_seller(client, monkeypatch):
    monkeypatch.setattr(settings, "SINGLE_OWNER_MODE", False, raising=False)
    client.post(
        reverse("accounts:register"),
        {
            "username": "clientx",
            "email": "clientx@example.com",
            "password1": "S3cret!Passw0rd",
            "password2": "S3cret!Passw0rd",
        },
    )
    assert User.objects.get(username="clientx").role == User.Role.CLIENT
