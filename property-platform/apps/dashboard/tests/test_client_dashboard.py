from django.urls import reverse

from apps.listings.models import Favorite, Listing
from apps.notifications.models import Notification

CLIENT_PAGES = [
    "dashboard:client_home",
    "listings:favorites",
    "inquiries:mine",
    "messaging:inbox",
    "appointments:mine",
    "applications:mine",
    "notifications:list",
    "accounts:profile",
    "accounts:password_change",
]


def test_every_client_page_loads_for_a_client(client, client_user):
    client.force_login(client_user)
    for name in CLIENT_PAGES:
        res = client.get(reverse(name))
        assert res.status_code == 200, name


def test_client_pages_require_login(client):
    for name in CLIENT_PAGES:
        res = client.get(reverse(name))
        assert res.status_code == 302 and "/accounts/login/" in res["Location"], name


def test_dashboard_index_routes_by_role(client, client_user, owner, admin_user, platform_owner):
    client.force_login(client_user)
    assert client.get(reverse("dashboard:index"))["Location"] == reverse("dashboard:client_home")
    client.force_login(owner)
    assert client.get(reverse("dashboard:index"))["Location"] == reverse("dashboard:owner_home")
    client.force_login(admin_user)
    assert client.get(reverse("dashboard:index"))["Location"] == reverse("dashboard:admin_home")
    client.force_login(platform_owner)
    assert client.get(reverse("dashboard:index"))["Location"] == reverse("admin:index")


def test_sidebar_adapts_to_client_owner_and_website_admin_roles(client, client_user, owner, admin_user):
    client.force_login(client_user)
    html = client.get(reverse("dashboard:client_home")).content.decode()
    assert "Saved properties" in html and "My viewings" in html and "Owner workspace" not in html
    client.force_login(owner)
    owner_html = client.get(reverse("dashboard:owner_home")).content.decode()
    assert "Owner workspace" in owner_html and "My properties" in owner_html
    assert "Website settings" not in owner_html and "User & role management" not in owner_html
    client.force_login(admin_user)
    admin_html = client.get(reverse("dashboard:admin_home")).content.decode()
    assert "Website operations" in admin_html and "Client & owner accounts" in admin_html


def test_dashboard_shell_uses_distinct_role_themes(client, client_user, owner, admin_user, platform_owner):
    cases = (
        (client_user, "dashboard:client_home", "dashboard-shell--client"),
        (owner, "dashboard:owner_home", "dashboard-shell--owner"),
        (admin_user, "dashboard:admin_home", "dashboard-shell--website-admin"),
        (platform_owner, "dashboard:owner_home", "dashboard-shell--superadmin"),
    )

    for user, route, theme_class in cases:
        client.force_login(user)
        response = client.get(reverse(route))
        assert response.status_code == 200
        assert theme_class.encode() in response.content


def test_owner_overview_is_scoped_to_owned_properties(client, owner, other_owner, client_user, make_listing):
    from django.utils import timezone

    from apps.applications.models import Application
    from apps.appointments.models import Appointment
    from apps.inquiries.models import Inquiry

    listing = make_listing(title="My listing")
    Inquiry.objects.create(listing=listing, name="Guest", contact="guest@example.com", message="Is it available?")
    Appointment.objects.create(listing=listing, client=client_user, scheduled_for=timezone.now(), status=Appointment.Status.REQUESTED)
    Application.objects.create(listing=listing, applicant=client_user, message="I am interested.")
    make_listing(owner=other_owner, title="Another publisher's listing")
    client.force_login(owner)
    response = client.get(reverse("dashboard:owner_home"))
    html = response.content.decode()
    assert "Total listings" in html and "Guest inquiries" in html
    assert "Viewing requests" in html and "Active applications" in html
    assert "My listing" in html
    assert "Another publisher's listing" not in html
    assert response.context["listing_count"] == 1
    assert response.context["inquiry_count"] == 1


def test_website_admin_dashboard_includes_platform_inquiry_management(client, client_user, owner, admin_user, make_listing):
    from apps.inquiries.models import Inquiry

    listing = make_listing()
    Inquiry.objects.create(listing=listing, name="Site visitor", contact="visitor@example.com", message="Please call me.")
    client.force_login(admin_user)
    overview = client.get(reverse("dashboard:admin_home"))
    assert overview.status_code == 200 and "Operations overview" in overview.content.decode()
    response = client.get(reverse("dashboard:admin_inquiries"))
    assert response.status_code == 200
    assert "visitor@example.com" in response.content.decode()

    client.force_login(owner)
    assert client.get(reverse("dashboard:admin_home")).status_code == 403
    assert client.get(reverse("dashboard:admin_inquiries")).status_code == 403
    client.force_login(client_user)
    assert client.get(reverse("dashboard:admin_home")).status_code == 403


def test_superadmin_has_separate_controls_from_website_admin_and_owner(client, platform_owner, admin_user, owner):
    client.force_login(platform_owner)
    response = client.get(reverse("dashboard:platform_home"))
    assert response.status_code == 200
    assert "Business overview" in response.content.decode()
    assert client.get(reverse("dashboard:moderation")).status_code == 200

    client.force_login(admin_user)
    assert client.get(reverse("dashboard:platform_home")).status_code == 403
    assert client.get(reverse("dashboard:admin_home")).status_code == 200
    client.force_login(owner)
    assert client.get(reverse("dashboard:platform_home")).status_code == 200


def test_overview_shows_next_confirmed_visit(client, client_user, owner, make_listing):
    from datetime import timedelta

    from django.utils import timezone

    from apps.appointments import services

    appt = services.request_visit(make_listing(title="Villa Soleil"), client_user, timezone.now() + timedelta(days=2))
    services.change(appt, "confirm", owner)
    client.force_login(client_user)
    html = client.get(reverse("dashboard:client_home")).content.decode()
    assert "Next visit" in html and "Villa Soleil" in html


def test_owner_can_choose_weekly_monthly_or_yearly_listing_activity(client, owner, make_listing):
    make_listing(title="New home for sale", listing_type="SALE")
    make_listing(title="New apartment for rent", listing_type="RENT")
    client.force_login(owner)

    for period in ("weekly", "monthly", "yearly"):
        response = client.get(reverse("dashboard:owner_home"), {"period": period})
        assert response.status_code == 200
        assert response.context["activity_period"] == period
        assert response.context["activity_total"] == 2
        assert sum(point["sale"] for point in response.context["activity_points"]) == 1
        assert sum(point["rent"] for point in response.context["activity_points"]) == 1


def test_saved_page_lists_and_removes(client, client_user, make_listing):
    listing = make_listing(title="Saved one")
    Favorite.objects.create(user=client_user, listing=listing)
    client.force_login(client_user)
    assert "Saved one" in client.get(reverse("listings:favorites")).content.decode()
    client.post(reverse("listings:favorite", args=[listing.pk]), {"next": reverse("listings:favorites")})
    assert not Favorite.objects.exists()


def test_profile_update_client(client, client_user):
    client.force_login(client_user)
    res = client.post(
        reverse("accounts:profile"), {"u-first_name": "Amina", "u-last_name": "Ngo", "u-email": "amina@x.com", "u-phone": "+237655001122"}
    )
    assert res.status_code == 302
    client_user.refresh_from_db()
    assert (client_user.first_name, client_user.email, client_user.phone) == ("Amina", "amina@x.com", "+237655001122")
    assert client_user.role == "CLIENT"  # role can never be changed from the profile


def test_client_can_upload_profile_avatar(client, client_user, png_file):
    client.force_login(client_user)
    response = client.post(
        reverse("accounts:profile"),
        {
            "u-first_name": "Amina",
            "u-email": client_user.email,
            "u-phone": "",
            "u-avatar": png_file("avatar.png"),
        },
    )

    assert response.status_code == 302
    client_user.refresh_from_db()
    assert client_user.avatar.name.startswith("profiles/")


def test_profile_cannot_escalate_role(client, client_user):
    client.force_login(client_user)
    client.post(reverse("accounts:profile"), {"u-email": "a@x.com", "u-role": "SUPERADMIN", "u-is_superuser": "on"})
    client_user.refresh_from_db()
    assert client_user.role == "CLIENT" and not client_user.is_superuser


def test_public_registration_cannot_create_platform_owner(client, db):
    response = client.post(
        reverse("accounts:register"),
        {
            "username": "not-platform-owner",
            "email": "intruder@example.com",
            "role": "SUPERADMIN",
            "password1": "Strong-password-123!",
            "password2": "Strong-password-123!",
        },
    )
    assert response.status_code == 302
    from apps.accounts.models import User

    assert User.objects.get(username="not-platform-owner").role == User.Role.CLIENT


def test_profile_update_owner_public_name(client, owner):
    client.force_login(owner)
    client.post(reverse("accounts:profile"), {"u-email": "o@x.com", "o-display_name": "Mbarga Immo", "o-bio": "Since 2010"})
    owner.owner_profile.refresh_from_db()
    assert owner.owner_profile.display_name == "Mbarga Immo"


def test_profile_requires_valid_email(client, client_user):
    client.force_login(client_user)
    res = client.post(reverse("accounts:profile"), {"u-email": "not-an-email"})
    assert res.status_code == 200


def test_password_change(client, client_user):
    client.force_login(client_user)
    res = client.post(
        reverse("accounts:password_change"), {"old_password": "pass12345!", "new_password1": "Br4nd-new-pass", "new_password2": "Br4nd-new-pass"}
    )
    assert res.status_code == 302
    client_user.refresh_from_db()
    assert client_user.check_password("Br4nd-new-pass")


def test_listing_page_shows_interaction_forms_by_audience(client, client_user, owner, make_listing):
    listing = make_listing()
    anon = client.get(listing.get_absolute_url()).content.decode()
    assert "Log in" in anon and "Request a visit" not in anon
    client.force_login(client_user)
    html = client.get(listing.get_absolute_url()).content.decode()
    assert "Request a visit" in html and "Apply to rent" in html and "Send a message" in html
    client.force_login(owner)
    own = client.get(listing.get_absolute_url()).content.decode()
    assert "Request a visit" not in own  # owners do not book visits on their own listing


def test_admin_approval_notifies_owner(client, admin_user, owner, make_listing):
    listing = make_listing(status="PENDING_REVIEW")
    client.force_login(admin_user)
    client.post(reverse("dashboard:listing_status", args=[listing.pk]), {"action": "approve"})
    assert Notification.objects.filter(user=owner, kind="LISTING", title__startswith="Your listing was approved").exists()


def test_price_edit_notifies_savers_when_still_public(client, admin_user, client_user, make_listing):
    from apps.listings.models import Favorite

    listing = make_listing(price=200000)
    Favorite.objects.create(user=client_user, listing=listing)
    client.force_login(admin_user)  # published listings stay live after owner edits
    data = {
        "title": listing.title,
        "description": listing.description,
        "category": "HOUSE",
        "listing_type": "RENT",
        "price": "150000",
        "currency": "XAF",
        "rent_period": "month",
        "city": "Yaoundé",
        "country": "CM",
        "owner": listing.owner_id,
        "action": "draft",
    }
    client.post(reverse("dashboard:owner_listing_edit", args=[listing.pk]), data)
    assert Listing.objects.get(pk=listing.pk).status == "PUBLISHED"
    assert Notification.objects.filter(user=client_user, kind="PRICE").count() == 1
