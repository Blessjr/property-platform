import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.urls import reverse

from apps.accounts.models import User
from apps.listings.models import Listing


@pytest.mark.django_db
def test_website_admin_can_create_owner_account_and_it_is_audited(client, admin_user, owner):
    client.force_login(admin_user)
    response = client.post(
        reverse("dashboard:owner_account_create"),
        {
            "username": "trusted-admin",
            "email": "trusted@example.com",
            "phone": "+237655001122",
            "password1": "Strong-password-123!",
            "password2": "Strong-password-123!",
        },
    )

    created = User.objects.get(username="trusted-admin")
    assert response.status_code == 302
    assert created.role == User.Role.OWNER
    assert not created.is_superuser and not created.is_staff
    assert created.owner_profile.display_name == created.username
    assert LogEntry.objects.filter(user=admin_user, object_id=str(created.pk)).exists()
    audit = client.get(reverse("dashboard:audit_log"))
    assert audit.status_code == 200
    assert b"Created owner account through the Website Admin workspace." in audit.content
    client.force_login(owner)
    assert client.get(reverse("dashboard:owner_account_create")).status_code == 403


@pytest.mark.django_db
def test_website_admin_can_suspend_clients_but_not_admin_accounts(client, admin_user, client_user):
    client.force_login(admin_user)
    response = client.post(
        reverse("dashboard:user_status", args=[client_user.pk]),
        {"action": "deactivate"},
    )
    client_user.refresh_from_db()
    assert response.status_code == 302
    assert not client_user.is_active
    assert LogEntry.objects.filter(user=admin_user, object_id=str(client_user.pk)).exists()

    assert client.post(reverse("dashboard:user_status", args=[admin_user.pk]), {"action": "deactivate"}).status_code == 404


@pytest.mark.django_db
def test_client_cannot_access_user_management(client, client_user):
    client.force_login(client_user)
    assert client.get(reverse("dashboard:user_management")).status_code == 403


@pytest.mark.django_db
def test_activity_history_is_scoped_for_owners_operational_for_admins_and_global_for_superadmins(
    client, owner, other_owner, admin_user, platform_owner, make_listing
):
    listing = make_listing(owner=owner)
    other_listing = make_listing(owner=other_owner, title="Other owner's property")
    admin_listing = make_listing(title="Admin-managed property")
    LogEntry.objects.log_actions(
        user_id=owner.pk,
        queryset=Listing.objects.filter(pk=listing.pk),
        action_flag=CHANGE,
        change_message="Owner-only activity.",
    )
    LogEntry.objects.log_actions(
        user_id=other_owner.pk,
        queryset=Listing.objects.filter(pk=other_listing.pk),
        action_flag=CHANGE,
        change_message="Another owner's activity.",
    )
    LogEntry.objects.log_actions(
        user_id=admin_user.pk,
        queryset=Listing.objects.filter(pk=admin_listing.pk),
        action_flag=CHANGE,
        change_message="Website operations activity.",
    )
    LogEntry.objects.log_actions(
        user_id=platform_owner.pk,
        queryset=Listing.objects.filter(pk=admin_listing.pk),
        action_flag=CHANGE,
        change_message="Superadmin-only activity.",
    )

    client.force_login(owner)
    owner_response = client.get(reverse("dashboard:audit_log"))
    assert owner_response.status_code == 200
    assert b"Owner-only activity." in owner_response.content
    assert b"Another owner's activity." not in owner_response.content
    assert b"Website operations activity." not in owner_response.content

    client.force_login(admin_user)
    admin_response = client.get(reverse("dashboard:audit_log"))
    assert admin_response.status_code == 200
    assert b"Owner-only activity." in admin_response.content
    assert b"Website operations activity." in admin_response.content
    assert b"Superadmin-only activity." not in admin_response.content

    client.force_login(platform_owner)
    superadmin_response = client.get(reverse("dashboard:audit_log"))
    assert superadmin_response.status_code == 200
    assert b"Superadmin-only activity." in superadmin_response.content
