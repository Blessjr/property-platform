"""Calendar query + recurring expansion + month/week grids."""

from __future__ import annotations

import calendar as _calendar
from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import CalendarEvent


def _aware(dt):
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def expand_recurrence(event, window_start, window_end):
    """Return `[starts_at,...]` occurrences of `event` within `[window_start, window_end]`."""
    window_start = _aware(datetime.combine(window_start, time.min) if not isinstance(window_start, datetime) else window_start)
    window_end = _aware(datetime.combine(window_end, time.max) if not isinstance(window_end, datetime) else window_end)
    first = event.starts_at
    rec = event.recurrence or CalendarEvent.Recurrence.NONE
    until = event.recurrence_until
    if rec == CalendarEvent.Recurrence.NONE:
        return [first] if window_start <= first <= window_end else []

    occurrences = []
    current = first
    guard = 0
    while current <= window_end and guard < 400:
        guard += 1
        if current >= window_start:
            occurrences.append(current)
        if until and current.date() > until:
            break
        if rec == CalendarEvent.Recurrence.DAILY:
            current = current + timedelta(days=1)
        elif rec == CalendarEvent.Recurrence.WEEKLY:
            current = current + timedelta(weeks=1)
        elif rec == CalendarEvent.Recurrence.BIWEEKLY:
            current = current + timedelta(weeks=2)
        elif rec == CalendarEvent.Recurrence.MONTHLY:
            # simple month step
            month = current.month + 1
            year = current.year + (1 if month > 12 else 0)
            month = 1 if month > 12 else month
            day = min(current.day, _calendar.monthrange(year, month)[1])
            current = current.replace(year=year, month=month, day=day)
        else:
            break
    return occurrences


def events_between(start, end, assigned_staff=None, service=None):
    """All events (incl. recurring occurrences) between `start`/`end`."""
    window_start = _aware(datetime.combine(start, time.min) if not isinstance(start, datetime) else start)
    window_end = _aware(datetime.combine(end, time.max) if not isinstance(end, datetime) else end)
    qs = CalendarEvent.objects.all()
    if assigned_staff is not None:
        qs = qs.filter(assigned_staff=assigned_staff)
    if service is not None:
        qs = qs.filter(service=service)
    # include events that started before window but recur inside it
    qs = qs.filter(starts_at__lte=window_end)
    results = []
    for event in qs:
        for occurrence in expand_recurrence(event, window_start, window_end):
            results.append({"event": event, "occurrence": occurrence, "title": event.title})
    results.sort(key=lambda x: x["occurrence"])
    return results


def month_calendar(year, month, assigned_staff=None):
    """Monthly grid `[[day...]]` + events per day for rendering."""
    cal = _calendar.Calendar(firstweekday=0)
    weeks = cal.monthdatescalendar(year, month)
    first_day = weeks[0][0]
    last_day = weeks[-1][-1]
    occurrences = events_between(first_day, last_day, assigned_staff=assigned_staff)
    by_day = {}
    for item in occurrences:
        d = item["occurrence"].date()
        by_day.setdefault(d, []).append(item)
    rendered = []
    for week in weeks:
        row = []
        for day in week:
            row.append({"date": day, "in_month": day.month == month, "events": by_day.get(day, []), "is_today": day == timezone.localdate()})
        rendered.append(row)
    return rendered


def week_calendar(anchor=None, assigned_staff=None):
    anchor = anchor or timezone.localdate()
    start = anchor - timedelta(days=anchor.weekday())
    end = start + timedelta(days=6)
    occurrences = events_between(start, end, assigned_staff=assigned_staff)
    by_day = {}
    for item in occurrences:
        by_day.setdefault(item["occurrence"].date(), []).append(item)
    days = []
    for i in range(7):
        day = start + timedelta(days=i)
        days.append({"date": day, "events": by_day.get(day, []), "is_today": day == timezone.localdate()})
    return {"start": start, "end": end, "days": days}
