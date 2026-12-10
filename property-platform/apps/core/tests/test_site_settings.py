import pytest
from django.urls import reverse

from apps.core.models import SiteSettings


@pytest.mark.django_db
def test_website_admin_can_edit_branding_and_contact_information(client, admin_user, owner, png_file):
    client.force_login(admin_user)
    response = client.post(
        reverse("dashboard:website_settings"),
        {
            "site_name": "Home & Land",
            "contact_email": "hello@example.com",
            "contact_phone": "+237 655 000 111",
            "contact_address": "Yaoundé, Cameroon",
            "whatsapp_url": "https://wa.me/237655000111",
            "facebook_url": "https://facebook.com/homeland",
            "tiktok_url": "https://www.tiktok.com/@homeland",
            "instagram_url": "",
            "linkedin_url": "",
            "logo": png_file("brand.png"),
        },
    )

    assert response.status_code == 302
    settings = SiteSettings.objects.get(pk=1)
    assert settings.site_name == "Home & Land"
    assert settings.logo.name.startswith("branding/")
    home = client.get(reverse("listings:home"))
    contact = client.get(reverse("contact"))
    assert home.context["SITE_NAME"] == "Home & Land"
    assert b"hello@example.com" in contact.content
    assert b"+237 655 000 111" in contact.content
    assert b"Yaound" in contact.content
    assert b"https://wa.me/237655000111" in contact.content
    assert b"https://facebook.com/homeland" in contact.content
    assert b"https://www.tiktok.com/@homeland" in contact.content
    assert b"Instagram" not in contact.content
    client.force_login(owner)
    assert client.get(reverse("dashboard:website_settings")).status_code == 403


@pytest.mark.django_db
def test_public_homepage_and_superadmin_login_shortcut(client):
    home = client.get("/")
    superadmin_login = client.get("/superadmin/accounts/login/")
    superadmin_home = client.get("/superadmin/")
    superadmin_browse = client.get("/superadmin/browse/?country=US")
    superadmin_dashboard = client.get("/superadmin/dashboard/reports/")

    assert home.status_code == 200
    assert b"Find a place that feels like yours." in home.content
    assert b"Owner sign in" not in home.content
    assert b"Website Admin sign in" not in home.content
    assert b"Create client account" not in home.content
    assert b"Sign In" in home.content
    assert b"Create Account" in home.content
    assert b'href="/accounts/login/"' in home.content
    assert b'href="/client/accounts/register/"' in home.content
    assert superadmin_login.status_code == 302
    assert superadmin_login["Location"] == "/django-admin/login/"
    assert superadmin_home.status_code == 302
    assert superadmin_home["Location"] == "/django-admin/"
    assert superadmin_browse.status_code == 302
    assert superadmin_browse["Location"] == "/browse/?country=US"
    assert superadmin_dashboard.status_code == 302
    assert superadmin_dashboard["Location"] == "/django-admin/"


@pytest.mark.django_db
def test_superadmin_home_shows_platform_metrics_and_audit_activity(client, platform_owner, admin_user, make_listing):
    make_listing(title="Visible listing", status="PUBLISHED")
    client.force_login(platform_owner)

    response = client.get("/django-admin/")

    assert response.status_code == 200
    assert b"Platform control center" in response.content
    assert b"Recent audited activity" in response.content
    assert response.context["active_listing_count"] == 1
    assert response.context["platform_user_count"] >= 1
    assert response.context["platform_superadmin_count"] == 1
    assert response.context["platform_website_admin_count"] == 1


@pytest.mark.django_db
def test_client_cannot_change_website_settings(client, client_user):
    client.force_login(client_user)
    response = client.get(reverse("dashboard:website_settings"))

    assert response.status_code == 403
