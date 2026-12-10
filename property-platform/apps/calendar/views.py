from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .models import CalendarEvent, Service, Staff


@login_required
def month(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except (TypeError, ValueError):
        year, month = today.year, today.month
    year = max(1, min(9999, year))
    month = max(1, min(12, month))
    grid = services.month_calendar(year, month)
    prev = month - 1 or 12
    prev_year = year - (1 if month == 1 else 0)
    nxt = month + 1 if month < 12 else 1
    next_year = year + (1 if month == 12 else 0)
    return render(
        request,
        "calendar/month.html",
        {
            "grid": grid,
            "year": year,
            "month": month,
            "page_title": "Calendar",
            "prev_year": prev_year,
            "prev_month": prev,
            "next_year": next_year,
            "next_month": nxt,
            "staff": Staff.objects.filter(active=True),
            "services": Service.objects.all(),
            "recurrence_choices": CalendarEvent.Recurrence.choices,
        },
    )


@login_required
def week(request):
    today = timezone.localdate()
    ctx = services.week_calendar(today)
    ctx.update({"page_title": "Week"})
    return render(request, "calendar/week.html", ctx)


@login_required
@require_POST
def event_create(request):
    title = (request.POST.get("title") or "").strip()[:200]
    starts = request.POST.get("starts_at") or ""
    if title and starts:
        from django.utils.dateparse import parse_datetime

        starts_at = parse_datetime(starts)
        if starts_at:
            if timezone.is_naive(starts_at):
                starts_at = timezone.make_aware(starts_at, timezone.get_current_timezone())
            ends_at = None
            if request.POST.get("ends_at"):
                ends_at = parse_datetime(request.POST["ends_at"])
                if ends_at and timezone.is_naive(ends_at):
                    ends_at = timezone.make_aware(ends_at, timezone.get_current_timezone())
            CalendarEvent.objects.create(
                title=title,
                description=(request.POST.get("description") or "").strip()[:1000],
                starts_at=starts_at,
                ends_at=ends_at,
                location=(request.POST.get("location") or "").strip()[:255],
                service_id=int(request.POST["service"]) if request.POST.get("service", "").isdigit() else None,
                assigned_staff_id=int(request.POST["assigned_staff"]) if request.POST.get("assigned_staff", "").isdigit() else None,
                recurrence=request.POST.get("recurrence") or CalendarEvent.Recurrence.NONE,
                created_by=request.user,
            )
            messages.success(request, "Event created.")
    return redirect("calendar:month")


@login_required
@require_POST
def event_delete(request, pk):
    event = get_object_or_404(CalendarEvent, pk=pk)
    event.delete()
    return redirect("calendar:month")


@login_required
def event_ics_download(request, pk):
    from django.http import HttpResponse

    event = get_object_or_404(CalendarEvent, pk=pk)
    from . import google_calendar

    body = google_calendar.event_ics(event)
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="event-{pk}.ics"'
    return response


@login_required
def calendar_ics_feed(request):
    from django.http import HttpResponse

    from . import google_calendar

    start = timezone.localdate().replace(day=1)
    events = services.events_between(start, start + timedelta(days=365))
    unique = {item["event"].pk: item["event"] for item in events}
    body = google_calendar.calendar_ics(list(unique.values()) or list(CalendarEvent.objects.all()[:200]))
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = 'inline; filename="propertyhub-calendar.ics"'
    return response


def event_google_calendar_link(request, pk):
    event = get_object_or_404(CalendarEvent, pk=pk)
    from . import google_calendar

    target = google_calendar.add_to_google_calendar_url(event)
    return redirect(target)


@login_required
def google_connect(request):
    from . import google_calendar

    if not google_calendar.google_oauth_available():
        messages.error(request, "Google Calendar isn't configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
        return redirect("calendar:month")
    import secrets

    state = secrets.token_urlsafe(24)
    request.session["google_calendar_oauth_state"] = state
    redirect_uri = request.build_absolute_uri("/calendar/google/callback/")
    return redirect(google_calendar.google_oauth_url(redirect_uri, state=state))


@login_required
def google_callback(request):
    from . import google_calendar
    from .models import GoogleCalendarConnection

    error = request.GET.get("error")
    if error:
        messages.error(request, f"Google Calendar connection failed: {error}")
        return redirect("calendar:month")
    code = request.GET.get("code", "")
    state = request.GET.get("state", "")
    if not code or state != request.session.pop("google_calendar_oauth_state", None):
        messages.error(request, "Invalid Google Calendar OAuth response.")
        return redirect("calendar:month")
    try:
        tokens = google_calendar.exchange_google_code(code, request.build_absolute_uri("/calendar/google/callback/"))
    except Exception as exc:  # noqa: BLE001
        messages.error(request, str(exc))
        return redirect("calendar:month")
    expires_in = tokens.get("expires_in")
    expiry = timezone.now() + timedelta(seconds=int(expires_in)) if expires_in else None
    conn, _ = GoogleCalendarConnection.objects.get_or_create(user=request.user, defaults={"calendar_id": "primary"})
    conn.access_token = tokens.get("access_token", "")
    conn.refresh_token = tokens.get("refresh_token") or conn.refresh_token
    conn.token_expiry = expiry
    conn.sync_enabled = True
    conn.save()
    messages.success(request, "Google Calendar connected.")
    return redirect("calendar:month")


@login_required
@require_POST
def google_sync_event(request, pk):
    from . import google_calendar
    from .models import GoogleCalendarConnection, GoogleEventLink

    event = get_object_or_404(CalendarEvent, pk=pk)
    conn = GoogleCalendarConnection.objects.filter(user=request.user, sync_enabled=True).first()
    if not conn or not conn.has_credentials():
        messages.error(request, "Connect Google Calendar first.")
        return redirect("calendar:month")
    access_token = conn.access_token
    if not access_token and conn.refresh_token:
        try:
            tokens = google_calendar.refresh_google_token(conn.refresh_token)
            access_token = tokens.get("access_token", "")
            conn.access_token = access_token
            conn.token_expiry = timezone.now() + timedelta(seconds=int(tokens.get("expires_in", 3600)))
            conn.save(update_fields=["access_token", "token_expiry", "updated_at"])
        except Exception as exc:  # noqa: BLE001
            messages.error(request, str(exc))
            return redirect("calendar:month")
    link = GoogleEventLink.objects.filter(event=event).first()
    try:
        remote_id = google_calendar.sync_event_to_google(
            access_token, event, calendar_id=conn.calendar_id or "primary", remote_event_id=link.remote_event_id if link else None
        )
        obj, _ = GoogleEventLink.objects.update_or_create(
            event=event,
            defaults={"remote_event_id": remote_id, "calendar_id": conn.calendar_id or "primary", "synced_at": timezone.now(), "last_error": ""},
        )
        messages.success(request, "Synced to Google Calendar.")
    except Exception as exc:  # noqa: BLE001
        if link:
            link.last_error = str(exc)[:500]
            link.save(update_fields=["last_error", "updated_at"])
        messages.error(request, str(exc))
    return redirect("calendar:month")
