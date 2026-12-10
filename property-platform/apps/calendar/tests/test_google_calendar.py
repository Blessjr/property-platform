from datetime import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.calendar import google_calendar
from apps.calendar.models import CalendarEvent, Staff


def _event(**kw):
    data = dict(
        title="Property Viewing; Dubai",
        description="Bring docs, keys",
        location="Dubai Marina",
        starts_at=timezone.make_aware(datetime(2026, 12, 9, 10, 0)),
    )
    data.update(kw)
    return CalendarEvent.objects.create(**data)


@pytest.mark.django_db
def test_event_ics_rfc5545():
    event = _event(recurrence=CalendarEvent.Recurrence.WEEKLY, recurrence_until=datetime(2026, 12, 31).date())
    ics = google_calendar.event_ics(event)
    assert "BEGIN:VCALENDAR" in ics
    assert "BEGIN:VEVENT" in ics
    assert "SUMMARY:Property Viewing\\; Dubai" in ics
    assert "DESCRIPTION:Bring docs\\, keys" in ics
    assert "LOCATION:Dubai Marina" in ics
    assert "RRULE:FREQ=WEEKLY" in ics
    assert "DTSTART:" in ics and "DTEND:" in ics
    assert "END:VCALENDAR" in ics
    assert "\r\n" in ics


@pytest.mark.django_db
def test_calendar_ics_feed():
    event = _event()
    out = google_calendar.calendar_ics([event])
    assert out.count("BEGIN:VEVENT") == 1


@pytest.mark.django_db
def test_add_to_google_calendar_url():
    event = _event()
    url = google_calendar.add_to_google_calendar_url(event)
    assert url.startswith("https://calendar.google.com/calendar/render?")
    assert "action=TEMPLATE" in url
    assert "text=Property+Viewing%3B+Dubai" in url or "Property+Viewing" in url
    assert "dates=" in url


@pytest.mark.django_db
def test_event_to_google_payload():
    staff = Staff.objects.create(name="Fatima")
    event = _event(assigned_staff=staff, recurrence=CalendarEvent.Recurrence.DAILY)
    payload = google_calendar.event_to_google(event)
    assert payload["summary"].startswith("Property Viewing")
    assert payload["location"] == "Dubai Marina"
    assert payload["start"]["dateTime"]
    assert payload["end"]["dateTime"]
    assert payload["recurrence"] == ["RRULE:FREQ=DAILY"]
    assert "Fatima" in payload["description"]


@pytest.mark.django_db
def test_recurrence_mapping():
    event = _event(recurrence=CalendarEvent.Recurrence.BIWEEKLY)
    assert google_calendar.recurrence_rrule(event) == ["RRULE:FREQ=WEEKLY;INTERVAL=2"]
    event.recurrence = CalendarEvent.Recurrence.MONTHLY
    assert google_calendar.recurrence_rrule(event) == ["RRULE:FREQ=MONTHLY"]


@pytest.mark.django_db
def test_oauth_url_when_configured(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "cid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secret")
    url = google_calendar.google_oauth_url("https://example.test/calendar/google/callback/", state="xyz")
    assert url.startswith(google_calendar.GOOGLE_OAUTH_AUTH_URL + "?")
    assert "client_id=cid" in url
    assert "access_type=offline" in url
    assert "scope=" in url
    assert google_calendar.GOOGLE_CALENDAR_SCOPE in __import__("urllib.parse", fromlist=["unquote"]).unquote(url)


@pytest.mark.django_db
def test_routes_render(client, admin_user):
    event = _event()
    client.force_login(admin_user)
    r = client.get(reverse("calendar:event_ics", args=[event.pk]))
    assert r.status_code == 200 and r["Content-Type"].startswith("text/calendar")
    assert b"BEGIN:VCALENDAR" in r.content
    r = client.get(reverse("calendar:calendar_ics"))
    assert r.status_code == 200
    # add-to-google redirects to Google (or returns error); test link builder instead
    assert google_calendar.add_to_google_calendar_url(event).startswith("https://calendar.google.com")
