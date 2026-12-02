import pytest
from django.urls import reverse

from apps.accounts.models import User

DASHBOARD = "dashboard:owner_listings"


@pytest.mark.django_db
def test_anonymous_is_redirected_to_login(client):
    res = client.get(reverse(DASHBOARD))
    assert res.status_code == 302 and "/accounts/login/" in res["Location"]


def test_client_is_forbidden(client, client_user):
    client.force_login(client_user)
    assert client.get(reverse(DASHBOARD)).status_code == 403
    assert client.get(reverse("dashboard:moderation")).status_code == 403


def test_owner_can_manage_own_dashboard_but_not_platform_moderation(client, owner, admin_user):
    client.force_login(owner)
    assert client.get(reverse(DASHBOARD)).status_code == 200
    assert client.get(reverse("dashboard:moderation")).status_code == 403
    client.force_login(admin_user)
    assert client.get(reverse("dashboard:moderation")).status_code == 200


def test_website_admin_has_platform_permissions_without_owner_role(client, admin_user, owner):
    client.force_login(admin_user)
    assert client.get(reverse("dashboard:moderation")).status_code == 200
    assert client.get(reverse("dashboard:admin_home")).status_code == 200
    assert client.get(reverse("dashboard:owner_home")).status_code == 403
    assert admin_user.is_staff and not admin_user.is_superuser
    client.force_login(owner)
    assert client.get(reverse("dashboard:admin_home")).status_code == 403


@pytest.mark.django_db
def test_register_cannot_create_admin_role(client):
    data = {"username": "sneaky", "email": "s@x.com", "role": "ADMIN", "phone": "",
            "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123"}
    res = client.post(reverse("accounts:register"), data)
    assert res.status_code == 302
    assert User.objects.get(username="sneaky").role == User.Role.CLIENT


@pytest.mark.django_db
def test_public_registration_cannot_create_owner_account(client):
    data = {"username": "newowner", "email": "n@x.com", "role": "OWNER", "phone": "",
            "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123"}
    res = client.post(reverse("accounts:register"), data)
    assert res.status_code == 302
    assert User.objects.get(username="newowner").role == User.Role.CLIENT


def test_public_roles_are_not_admin_authority():
    assert {value for value, _label in User.Role.choices} == {
        "CLIENT", "OWNER", "WEBSITE_ADMIN", "SUPERADMIN"
    }


@pytest.mark.django_db
def test_non_superuser_cannot_promote_self_to_superadmin(make_user):
    user = make_user("cannot-promote")
    user.role = User.Role.SUPERADMIN
    user.save()

    user.refresh_from_db()
    assert user.role == User.Role.CLIENT
    assert not user.is_staff and not user.is_superuser


@pytest.mark.django_db
def test_superuser_is_canonical_superadmin(platform_owner):
    assert platform_owner.role == User.Role.SUPERADMIN
    assert platform_owner.is_staff and platform_owner.is_superuser
