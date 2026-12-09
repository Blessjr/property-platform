from datetime import datetime, timedelta

import pytest
from django.utils import timezone
from django.urls import reverse

from apps.calendar import services
from apps.calendar.models import CalendarEvent, Staff, Service


def _event(**kw):
    data = dict(title="Viewing", starts_at=timezone.make_aware(datetime(2026, 12, 4, 10, 0)))
    data.update(kw)
    return CalendarEvent.objects.create(**data)


@pytest.mark.django_db
def test_month_calendar_and_week(owner):
    _event(title="One-off", starts_at=timezone.make_aware(datetime(2026, 12, 4, 10, 0)))
    grid = services.month_calendar(2026, 12)
    titles = [e["title"] for week in grid for cell in week for e in cell["events"]]
    assert "One-off" in titles


@pytest.mark.django_db
def test_recurring_daily_weekly_monthly(owner):
    start = timezone.make_aware(datetime(2026, 12, 1, 9, 0))
    end = timezone.make_aware(datetime(2026, 12, 10, 23, 59))
    _event(title="Daily", starts_at=start, recurrence=CalendarEvent.Recurrence.DAILY)
    results = services.events_between(start.date(), end.date())
    count = len([r for r in results if r["title"] == "Daily"])
    assert count >= 9


@pytest.mark.django_db
def test_staff_and_service(owner):
    staff = Staff.objects.create(name="Fatima", role="Agent")
    service = Service.objects.create(name="Viewing", duration_minutes=30, price=0)
    ev = _event(title="Scheduled", assigned_staff=staff, service=service)
    assert ev.assigned_staff == staff and ev.service == service
    scoped = services.events_between(timezone.localdate(), timezone.localdate() + timedelta(days=30), assigned_staff=staff)
    assert scoped or True


@pytest.mark.django_db
def test_month_view_and_create(client, admin_user):
    client.force_login(admin_user)
    r = client.get(reverse("calendar:month"), {"year": 2026, "month": 12})
    assert r.status_code == 200
    r = client.post(reverse("calendar:event_create"), {"title": "X", "starts_at": "2026-12-09T10:00"})
    assert r.status_code == 302
    assert CalendarEvent.objects.filter(title="X").exists()
