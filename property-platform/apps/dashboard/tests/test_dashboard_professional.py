from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.inquiries.models import Inquiry
from apps.listings.models import Favorite, ListingView
from apps.messaging.models import Conversation, Message


@pytest.mark.django_db
def test_client_overview_real_data_and_empty_states(client, client_user, make_listing):
    listing = make_listing(title="Saved Dubai villa", city="Dubai")
    Favorite.objects.create(user=client_user, listing=listing)
    Inquiry.objects.create(listing=listing, client=client_user, name="Client", contact="client@example.com", message="Please call me.")
    Appointment.objects.create(
        listing=listing, client=client_user, scheduled_for=timezone.now() + timedelta(days=1), status=Appointment.Status.CONFIRMED
    )
    Application.objects.create(listing=listing, applicant=client_user, message="Interested.", status=Application.Status.SUBMITTED)
    conversation = Conversation.objects.create(listing=listing, client=client_user)
    Message.objects.create(conversation=conversation, sender=listing.owner, body="Hello")

    session = client.session
    session["propertyhub_recently_viewed"] = [listing.pk]
    session.save()
    client.force_login(client_user)
    # Preserve recently viewed across force_login.
    session = client.session
    session["propertyhub_recently_viewed"] = [listing.pk]
    session.save()

    response = client.get(reverse("dashboard:client_home"))
    assert response.status_code == 200
    context = response.context
    assert context["saved_count"] == 1
    assert context["active_inquiries"] == 1
    assert context["open_visits"] == 1
    assert context["submitted_applications"] == 1
    assert context["recently_viewed_count"] == 1
    assert context["unread_messages"] == 1
    assert any(chart["total"] == 1 for chart in context["client_charts"] if chart["title"] == "Saved properties")
    assert any(chart["total"] == 1 for chart in context["client_charts"] if chart["title"] == "Inquiry activity")
    assert context["recently_viewed"][0].pk == listing.pk
    assert isinstance(context["recommendations"], list)

    html = response.content.decode("utf-8")
    assert "Saved Dubai villa" in html


@pytest.mark.django_db
def test_public_listing_view_recorded_but_owner_view_excluded(client, client_user, owner, make_listing):
    listing = make_listing(title="Recorded views", city="Dubai")

    response = client.get(listing.get_absolute_url())
    assert response.status_code == 200
    event = ListingView.objects.get(listing=listing)
    assert event.viewer is None
    assert event.session_key
    listing.refresh_from_db()
    assert listing.views == 1

    client.force_login(owner)
    response = client.get(listing.get_absolute_url())
    assert response.status_code == 200
    # Owner views are excluded from public view totals and events.
    assert ListingView.objects.filter(listing=listing).count() == 1
    listing.refresh_from_db()
    assert listing.views == 1


@pytest.mark.django_db
def test_owner_performance_uses_real_events_and_supports_filters(client, owner, client_user, make_listing):
    listing = make_listing(
        owner=owner, title="Dubai Marina Apartment", category="APARTMENT", city="Dubai Marina", listing_type="RENT", status="PUBLISHED"
    )
    other = make_listing(owner=owner, title="Other Land", category="LAND", city="Al Ain", listing_type="SALE", status="PUBLISHED")
    listing.views = 5
    listing.save(update_fields=["views"])
    ListingView.objects.create(listing=listing, viewer=client_user, session_key="session-a")
    ListingView.objects.create(listing=listing, viewer=None, session_key="session-a")
    ListingView.objects.create(listing=listing, viewer=client_user, session_key="session-b")
    ListingView.objects.create(listing=other, viewer=client_user, session_key="session-c")
    Inquiry.objects.create(listing=listing, client=client_user, name="Lead", contact="lead@example.com", message="Available?")
    Favorite.objects.create(user=client_user, listing=listing)
    Appointment.objects.create(listing=listing, client=client_user, scheduled_for=timezone.now() + timedelta(days=1))
    Application.objects.create(listing=listing, applicant=client_user, message="Interested")

    client.force_login(owner)
    response = client.get(
        reverse("dashboard:owner_home"),
        {"range": "30d", "property_type": "APARTMENT", "location": "Dubai Marina", "listing_type": "RENT"},
    )
    assert response.status_code == 200
    context = response.context
    totals = context["performance_totals"]
    assert totals["views"] == 3
    assert totals["unique_views"] == 2
    assert totals["inquiries"] == 1
    assert totals["favorites"] == 1
    assert totals["viewing_requests"] == 1
    assert totals["applications"] == 1
    assert totals["engagement_rate"] is not None
    assert context["most_viewed"][0].pk == listing.pk
    assert len(context["most_viewed"]) == 1
    assert context["most_contacted"][0]["listing__title"] == listing.title
    category_labels = {row["label"] for row in context["category_distribution"]}
    assert "Apartment" in category_labels
    assert context["views_total"] == 5

    rendered = response.content.decode("utf-8")
    assert "Property performance analytics" in rendered
    assert "Last 12 months" in rendered
    assert "Custom date range" in rendered
    assert "No matching views" not in rendered


@pytest.mark.django_db
def test_owner_performance_custom_date_range_and_empty_results(client, owner, make_listing):
    listing = make_listing(owner=owner, title="Range test", city="Dubai")
    event = ListingView.objects.create(listing=listing, session_key="x")
    old = timezone.now() - timedelta(days=45)
    ListingView.objects.filter(pk=event.pk).update(created_at=old)

    client.force_login(owner)
    today = timezone.localdate()
    response = client.get(
        reverse("dashboard:owner_home"),
        {"range": "custom", "start": (today - timedelta(days=60)).isoformat(), "end": today.isoformat()},
    )
    totals = response.context["performance_totals"]
    assert totals["views"] == 1
    empty = client.get(reverse("dashboard:owner_home"), {"range": "7d"})
    assert empty.context["performance_totals"]["views"] == 0
    assert empty.context["performance_totals"]["engagement_rate"] is None
    assert "No matching views were recorded in this period." in empty.content.decode("utf-8")


@pytest.mark.django_db
def test_admin_real_kpis_breakdowns_period_and_filters(client, admin_user, client_user, make_listing):
    listing = make_listing(title="Admin listing", category="VILLA", city="Dubai Marina", listing_type="SALE", status="PUBLISHED")
    listing.views = 7
    listing.save(update_fields=["views"])
    ListingView.objects.create(listing=listing, session_key="admin-view")
    Inquiry.objects.create(listing=listing, client=client_user, name="Lead", contact="lead@example.com", message="Hello")
    make_listing(title="Sold", status="SOLD")
    make_listing(title="Rented", status="RENTED")

    client.force_login(admin_user)
    response = client.get(
        reverse("dashboard:admin_home"), {"range": "30d", "property_type": "VILLA", "location": "Dubai Marina", "listing_type": "SALE"}
    )
    assert response.status_code == 200
    monitoring = response.context["monitoring"]
    kpi_values = {kpi["key"]: kpi["value"] for kpi in monitoring["kpis"]}
    assert kpi_values["listings"] >= 3
    assert kpi_values["sold"] == 1
    assert kpi_values["rented"] == 1
    assert kpi_values["property_views"] >= 7
    assert kpi_values["inquiries"] == 1
    assert kpi_values["viewings"] == 0
    assert kpi_values["applications"] == 0

    assert monitoring["chart_start"].isoformat()
    assert any(row["label"] == "Villa" for row in monitoring["category_breakdown"])
    assert any(row["location"] == "Dubai Marina" for row in monitoring["location_breakdown"])
    assert response.context["filtered_listing_analytics"]["total"] == 1
    assert response.context["filtered_listing_analytics"]["views"] == 7
    rendered = response.content.decode("utf-8")
    assert "Geographic" in rendered
    assert "Villa" in rendered
    assert "No listings match these filters." not in rendered


@pytest.mark.django_db
def test_admin_analytics_empty_and_unauthorized(client, client_user, owner):
    from apps.accounts.models import User

    admin_user = User.objects.create_user(
        username="admin_empty", email="admin_empty@example.com", password="S3cret!Passw0rd", role=User.Role.WEBSITE_ADMIN
    )
    client.force_login(admin_user)
    response = client.get(reverse("dashboard:admin_home"), {"range": "7d", "property_type": "LAND", "location": "No Such Place"})
    assert response.status_code == 200
    assert response.context["filtered_listing_analytics"]["total"] == 0
    assert "No listings match these filters." in response.content.decode("utf-8")

    client.force_login(client_user)
    assert client.get(reverse("dashboard:admin_home")).status_code == 403
    client.force_login(owner)
    assert client.get(reverse("dashboard:admin_home")).status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["CLIENT", "OWNER", "WEBSITE_ADMIN", "SUPERADMIN"])
def test_shared_dashboard_shell_responsive_accessible_hooks(client, client_user, owner, admin_user, platform_owner, role):
    users = {"CLIENT": client_user, "OWNER": owner, "WEBSITE_ADMIN": admin_user, "SUPERADMIN": platform_owner}
    user = users[role]
    client.force_login(user)
    route = {
        "CLIENT": "dashboard:client_home",
        "OWNER": "dashboard:owner_home",
        "WEBSITE_ADMIN": "dashboard:admin_home",
        "SUPERADMIN": "dashboard:owner_home",
    }[role]
    response = client.get(reverse(route))
    assert response.status_code == 200
    html = response.content.decode("utf-8")
    for hook in (
        "dashboard-sidebar",
        "dashboard-drawer-open",
        "dashboard-drawer-close",
        "dashboard-drawer-backdrop",
        "dashboard-sidebar-collapse",
        "dashboard-topbar-search",
        "dashboard-notification-center",
        "dashboard-profile-menu",
        "dashboard-quick-action",
        "dashboard-breadcrumb",
        "dashboard-nav-label",
        "dashboard-kpi",
    ):
        assert hook in html, hook
    assert 'aria-controls="nav-menu"' in html or 'id="nav-menu"' in html
    assert "dashboard-shell--" in html
    assert "Log out" in html
