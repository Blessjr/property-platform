from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.appointments import services
from apps.appointments.models import Appointment
from apps.notifications.models import Notification


def soon(hours=48):
    return timezone.now() + timedelta(hours=hours)


def test_request_creates_appointment_and_notifies_owner(client_user, owner, make_listing):
    appt = services.request_visit(make_listing(), client_user, soon(), "Morning please")
    assert appt.status == "REQUESTED"
    assert Notification.objects.filter(user=owner, kind="APPOINTMENT").exists()


@pytest.mark.parametrize("delta", [timedelta(hours=-1), timedelta(minutes=5), timedelta(days=120)])
def test_time_window_enforced(client_user, make_listing, delta):
    with pytest.raises(ValidationError):
        services.request_visit(make_listing(), client_user, timezone.now() + delta)


def test_cannot_visit_own_or_unpublished_listing(owner, client_user, make_listing):
    with pytest.raises(ValidationError):
        services.request_visit(make_listing(), owner, soon())
    with pytest.raises(ValidationError):
        services.request_visit(make_listing(status="DRAFT"), client_user, soon())


def test_open_request_limit(client_user, make_listing):
    listing = make_listing()
    for i in range(services.MAX_OPEN_PER_LISTING):
        services.request_visit(listing, client_user, soon(24 + i * 3))
    with pytest.raises(ValidationError):
        services.request_visit(listing, client_user, soon(100))


def test_owner_confirms_and_client_is_notified(client_user, owner, make_listing):
    appt = services.request_visit(make_listing(), client_user, soon())
    services.change(appt, "confirm", owner, "See you at the gate")
    appt.refresh_from_db()
    assert appt.status == "CONFIRMED" and appt.owner_note == "See you at the gate"
    assert Notification.objects.filter(user=client_user, kind="APPOINTMENT").exists()


def test_overlapping_confirmation_is_blocked(make_user, owner, client_user, make_listing):
    listing = make_listing()
    when = soon()
    first = services.request_visit(listing, client_user, when)
    other = services.request_visit(listing, make_user("client2"), when + timedelta(minutes=30))
    services.change(first, "confirm", owner)
    with pytest.raises(ValidationError):
        services.change(other, "confirm", owner)
    services.change(other, "decline", owner)  # declining is still fine


def test_client_cannot_confirm_but_can_cancel(client_user, make_listing):
    appt = services.request_visit(make_listing(), client_user, soon())
    with pytest.raises(PermissionDenied):
        services.change(appt, "confirm", client_user)
    services.change(appt, "cancel", client_user)
    assert Appointment.objects.get().status == "CANCELLED"
    with pytest.raises(ValidationError):
        services.change(appt, "cancel", client_user)  # no longer open


def test_stranger_cannot_touch(make_user, client_user, make_listing):
    appt = services.request_visit(make_listing(), client_user, soon())
    with pytest.raises(PermissionDenied):
        services.change(appt, "cancel", make_user("stranger"))


def test_complete_only_after_visit_time(client_user, owner, make_listing):
    appt = services.request_visit(make_listing(), client_user, soon())
    services.change(appt, "confirm", owner)
    with pytest.raises(ValidationError):
        services.change(appt, "complete", owner)  # in the future
    Appointment.objects.filter(pk=appt.pk).update(scheduled_for=timezone.now() - timedelta(hours=1))
    appt.refresh_from_db()
    services.change(appt, "complete", owner)
    assert appt.status == "COMPLETED"


def test_views_end_to_end(client, client_user, owner, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    when = (timezone.localtime(soon()) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    res = client.post(reverse("appointments:request", args=[listing.pk]), {"scheduled_for": when, "note": "hi"})
    assert res.status_code == 302 and Appointment.objects.count() == 1
    assert listing.title in client.get(reverse("appointments:mine")).content.decode()
    assert client.get(reverse("appointments:incoming")).status_code == 403  # clients cannot see the owner page

    appt = Appointment.objects.get()
    client.force_login(owner)
    assert client_user.username in client.get(reverse("appointments:incoming")).content.decode()
    client.post(reverse("appointments:act", args=[appt.pk]), {"action": "confirm", "from": "owner"})
    appt.refresh_from_db()
    assert appt.status == "CONFIRMED"


def test_visit_datetime_is_interpreted_in_visitors_browser_timezone(client, client_user, make_listing):
    zone = ZoneInfo("America/New_York")
    listing = make_listing()
    client.force_login(client_user)
    client.cookies["browser_timezone"] = "America/New_York"
    local_time = timezone.localtime(soon(), zone) + timedelta(days=1)
    submitted_time = local_time.strftime("%Y-%m-%dT%H:%M")

    response = client.post(
        reverse("appointments:request", args=[listing.pk]),
        {"scheduled_for": submitted_time, "note": ""},
    )

    assert response.status_code == 302
    appointment = Appointment.objects.get()
    assert timezone.localtime(appointment.scheduled_for, zone).strftime("%Y-%m-%dT%H:%M") == submitted_time


def test_private_listing_address_is_shared_only_after_visit_confirmation(client, client_user, owner, make_listing):
    listing = make_listing(address="18 Private Road")
    appt = services.request_visit(listing, client_user, soon())
    client.force_login(client_user)

    requested_html = client.get(reverse("appointments:mine")).content.decode()
    assert "18 Private Road" not in requested_html
    assert "The address is available after the owner confirms the visit." in requested_html

    services.change(appt, "confirm", owner)
    confirmed_html = client.get(reverse("appointments:mine")).content.decode()
    assert "18 Private Road" in confirmed_html
    assert "google.com/maps" not in confirmed_html


def test_bad_datetime_is_rejected(client, client_user, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    client.post(reverse("appointments:request", args=[listing.pk]), {"scheduled_for": "tomorrow-ish"})
    assert Appointment.objects.count() == 0
