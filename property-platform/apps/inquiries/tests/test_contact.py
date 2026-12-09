import pytest
from django.urls import reverse

from apps.inquiries.models import ContactMessage, Inquiry


@pytest.mark.django_db
def test_contact_page_saves_support_request(client):
    response = client.post(
        reverse("contact"),
        {
            "name": "Amina",
            "email": "amina@example.com",
            "subject": "Help with my account",
            "message": "I need help updating my email address.",
        },
    )

    assert response.status_code == 302
    saved = ContactMessage.objects.get()
    assert saved.name == "Amina"
    assert saved.subject == "Help with my account"
    assert saved.status == ContactMessage.Status.NEW
    assert saved.user is None


@pytest.mark.django_db
def test_admin_can_update_contact_request_status(client, admin_user):
    contact_message = ContactMessage.objects.create(
        name="Amina",
        email="amina@example.com",
        subject="Help",
        message="Please contact me.",
    )
    client.force_login(admin_user)

    response = client.post(
        reverse("dashboard:support_status", args=[contact_message.pk]),
        {"status": ContactMessage.Status.RESOLVED},
    )

    contact_message.refresh_from_db()
    assert response.status_code == 302
    assert contact_message.status == ContactMessage.Status.RESOLVED


@pytest.mark.django_db
def test_clients_cannot_manage_contact_request_status(client, client_user):
    contact_message = ContactMessage.objects.create(
        name="Amina",
        email="amina@example.com",
        subject="Help",
        message="Please contact me.",
    )
    client.force_login(client_user)

    response = client.post(
        reverse("dashboard:support_status", args=[contact_message.pk]),
        {"status": ContactMessage.Status.RESOLVED},
    )

    contact_message.refresh_from_db()
    assert response.status_code == 403
    assert contact_message.status == ContactMessage.Status.NEW


@pytest.mark.django_db
def test_authenticated_roles_can_only_view_their_own_sent_property_inquiries(client, client_user, owner, admin_user, platform_owner, make_listing):
    listing = make_listing()
    users = (client_user, owner, admin_user, platform_owner)
    for user in users:
        Inquiry.objects.create(
            listing=listing,
            client=user,
            name=user.username,
            contact=user.email,
            message=f"Private inquiry from {user.username}",
        )

    for user in users:
        client.force_login(user)
        response = client.get(reverse("inquiries:mine"))

        assert response.status_code == 200
        assert f"Private inquiry from {user.username}".encode() in response.content
        for other_user in users:
            if other_user != user:
                assert f"Private inquiry from {other_user.username}".encode() not in response.content
