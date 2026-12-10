"""Google Calendar interoperability + OAuth-ready sync.

Exports RFC 5545 iCalendar (`.ics`) for Google Calendar import/subscription,
builds "Add to Google Calendar" links, maps events to Google Calendar API v3
payloads + `RRULE`, and implements OAuth + `events.list` / `events.insert` /
`events.update` / `events.delete` / `calendarList` calls using `urllib` (no SDK).

Real account sync requires `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, a
registered OAuth redirect URI and OAuth scope
`https://www.googleapis.com/auth/calendar.events` (+ `calendar.readonly`).
Credentials are never rendered. No live Google test is performed here.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from urllib import parse
from urllib import request as urllib_request
from urllib.error import URLError

from django.utils import timezone

from .models import CalendarEvent

GOOGLE_CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"
GOOGLE_CALENDAR_LIST_SCOPE = "https://www.googleapis.com/auth/calendar.readonly"
GOOGLE_CALENDAR_API = "https://www.googleapis.com/calendar/v3"
GOOGLE_OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_CALENDAR_RENDER_URL = "https://calendar.google.com/calendar/render"

PRODID = "-//PropertyHub//Calendar//EN"


# ------------------------------- iCalendar (RFC 5545) -------------------------------
def _ics_escape(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _utc(dt):
    if dt is None:
        return None
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def _local_dt(dt):
    if timezone.is_naive(dt):
        return dt
    return timezone.localtime(dt).replace(tzinfo=None)


def recurrence_rrule(event) -> list[str]:
    """Map `CalendarEvent.recurrence` → iCalendar/Google `RRULE` lines."""
    rec = event.recurrence or CalendarEvent.Recurrence.NONE
    if rec == CalendarEvent.Recurrence.NONE:
        return []
    freq = {
        CalendarEvent.Recurrence.DAILY: "DAILY",
        CalendarEvent.Recurrence.WEEKLY: "WEEKLY",
        CalendarEvent.Recurrence.BIWEEKLY: "WEEKLY",
        CalendarEvent.Recurrence.MONTHLY: "MONTHLY",
    }.get(rec)
    if not freq:
        return []
    parts = [f"FREQ={freq}"]
    if rec == CalendarEvent.Recurrence.BIWEEKLY:
        parts.append("INTERVAL=2")
    if event.recurrence_until:
        until_dt = datetime.combine(event.recurrence_until, datetime.max.time(), tzinfo=UTC)
        parts.append("UNTIL=" + until_dt.strftime("%Y%m%dT%H%M%SZ"))
    return ["RRULE:" + ";".join(parts)]


def _event_end(event):
    if event.ends_at:
        return event.ends_at
    if event.all_day:
        return event.starts_at + timedelta(days=1)
    return event.starts_at + timedelta(minutes=30)


def event_ics(event, *, calendar_name="PropertyHub") -> str:
    """Single event → RFC 5545 `.ics` document."""
    stamp = _utc(timezone.now())
    start = _utc(event.starts_at)
    end = _utc(_event_end(event))
    uid = f"event-{event.pk}@propertyhub"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{_ics_escape(calendar_name)}",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{start}",
        f"DTEND:{end}",
        f"SUMMARY:{_ics_escape(event.title)}",
    ]
    if event.description:
        lines.append(f"DESCRIPTION:{_ics_escape(event.description)}")
    if event.location:
        lines.append(f"LOCATION:{_ics_escape(event.location)}")
    if event.assigned_staff:
        lines.append(f"X-ASSIGNED-STAFF:{_ics_escape(event.assigned_staff.name)}")
    if event.service:
        lines.append(f"X-SERVICE:{_ics_escape(event.service.name)}")
    lines.extend(recurrence_rrule(event))
    lines.extend(["END:VEVENT", "END:VCALENDAR", ""])
    return "\r\n".join(lines)


def calendar_ics(events, *, calendar_name="PropertyHub") -> str:
    """Multiple events → one `.ics` calendar document."""
    stamp = _utc(timezone.now())
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN", f"X-WR-CALNAME:{_ics_escape(calendar_name)}"]
    for event in events:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:event-{event.pk}@propertyhub",
                f"DTSTAMP:{stamp}",
                f"DTSTART:{_utc(event.starts_at)}",
                f"DTEND:{_utc(_event_end(event))}",
                f"SUMMARY:{_ics_escape(event.title)}",
            ]
        )
        if event.description:
            lines.append(f"DESCRIPTION:{_ics_escape(event.description)}")
        if event.location:
            lines.append(f"LOCATION:{_ics_escape(event.location)}")
        lines.extend(recurrence_rrule(event))
        lines.append("END:VEVENT")
    lines.extend(["END:VCALENDAR", ""])
    return "\r\n".join(lines)


def add_to_google_calendar_url(event) -> str:
    """`https://calendar.google.com/calendar/render?action=TEMPLATE` link for an event."""
    start = _utc(event.starts_at) or _utc(timezone.now())
    end = _utc(_event_end(event)) or start
    dates = f"{start}/{end}"
    params = {
        "action": "TEMPLATE",
        "text": event.title or "Event",
        "dates": dates,
        "details": event.description or "",
        "location": event.location or "",
    }
    rrule = recurrence_rrule(event)
    if rrule:
        params["recur"] = "\n".join(rrule)
    return GOOGLE_CALENDAR_RENDER_URL + "?" + parse.urlencode(params)


# ------------------------------- Google Calendar API payload -------------------------------
def event_to_google(event) -> dict:
    """Map `CalendarEvent` → Google Calendar API v3 `Event` resource."""
    start_dt = event.starts_at
    end_dt = _event_end(event)
    tzname = timezone.get_current_timezone_name()
    if event.all_day:
        start = {"date": start_dt.date().isoformat()}
        end = {"date": _event_end(event).date().isoformat()}
    else:
        start = {"dateTime": _local_dt(start_dt).isoformat(), "timeZone": tzname}
        end = {"dateTime": _local_dt(end_dt).isoformat(), "timeZone": tzname}
    payload = {
        "summary": event.title or "Event",
        "description": event.description or "",
        "location": event.location or "",
        "start": start,
        "end": end,
        "source": {"title": "PropertyHub", "url": ""},
    }
    if event.assigned_staff:
        payload["description"] = (payload["description"] + f"\nAssigned staff: {event.assigned_staff.name}").strip()
    recurrence = recurrence_rrule(event)
    if recurrence:
        payload["recurrence"] = recurrence
    return payload


# ------------------------------- OAuth + API (urllib; verified only when credentials exist) -------------------------------
def google_oauth_config():
    return {
        "client_id": os.environ.get("GOOGLE_CLIENT_ID", ""),
        "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET", ""),
        "scope": os.environ.get("GOOGLE_CALENDAR_SCOPE", GOOGLE_CALENDAR_SCOPE + " " + GOOGLE_CALENDAR_LIST_SCOPE),
    }


def google_oauth_available() -> bool:
    cfg = google_oauth_config()
    return bool(cfg["client_id"] and cfg["client_secret"])


def google_oauth_url(redirect_uri, state="", scope=None):
    cfg = google_oauth_config()
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": scope or cfg["scope"],
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
    }
    if state:
        params["state"] = state
    return GOOGLE_OAUTH_AUTH_URL + "?" + parse.urlencode(params)


def _post_form(url, fields):
    data = parse.urlencode(fields).encode("utf-8")
    req = urllib_request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib_request.urlopen(req, timeout=30) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def exchange_google_code(code, redirect_uri):
    """Exchange OAuth `code` for tokens. Requires `GOOGLE_CLIENT_ID/SECRET`. Returns token dict."""
    cfg = google_oauth_config()
    if not google_oauth_available():
        raise RuntimeError("Google OAuth is not configured (GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET).")
    return _post_form(
        GOOGLE_OAUTH_TOKEN_URL,
        {
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    )


def refresh_google_token(refresh_token):
    cfg = google_oauth_config()
    if not google_oauth_available():
        raise RuntimeError("Google OAuth is not configured.")
    return _post_form(
        GOOGLE_OAUTH_TOKEN_URL,
        {
            "refresh_token": refresh_token,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "grant_type": "refresh_token",
        },
    )


def _api(method, path, access_token, body=None, params=None):
    url = GOOGLE_CALENDAR_API + path
    if params:
        url += "?" + parse.urlencode(params)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib_request.Request(
        url, data=data, method=method, headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    )
    try:
        with urllib_request.urlopen(req, timeout=30) as resp:  # noqa: S310
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except URLError as exc:
        raise RuntimeError(f"Google Calendar API error: {exc}") from exc


def list_calendars(access_token):
    return _api("GET", "/users/me/calendarList", access_token).get("items", [])


def list_events(access_token, calendar_id="primary", time_min=None, time_max=None, max_results=50):
    params = {"singleEvents": "true", "orderBy": "startTime", "maxResults": max_results}
    if time_min:
        params["timeMin"] = time_min
    if time_max:
        params["timeMax"] = time_max
    return _api("GET", f"/calendars/{parse.quote(calendar_id)}/events", access_token, params=params).get("items", [])


def insert_event(access_token, event, calendar_id="primary"):
    return _api(
        "POST",
        f"/calendars/{parse.quote(calendar_id)}/events",
        access_token,
        body=event_to_google(event) if isinstance(event, CalendarEvent) else event,
    )


def update_event(access_token, event_id, event, calendar_id="primary"):
    body = event_to_google(event) if isinstance(event, CalendarEvent) else event
    return _api("PUT", f"/calendars/{parse.quote(calendar_id)}/events/{parse.quote(event_id)}", access_token, body=body)


def delete_event(access_token, event_id, calendar_id="primary"):
    return _api("DELETE", f"/calendars/{parse.quote(calendar_id)}/events/{parse.quote(event_id)}", access_token)


def sync_event_to_google(access_token, event, calendar_id="primary", remote_event_id=None):
    """Insert or update `event` in Google Calendar. Returns remote event id."""
    if remote_event_id:
        remote = update_event(access_token, remote_event_id, event, calendar_id=calendar_id)
    else:
        remote = insert_event(access_token, event, calendar_id=calendar_id)
    return remote.get("id", remote_event_id or "")
