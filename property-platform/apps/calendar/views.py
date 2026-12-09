from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .models import CalendarEvent, Staff, Service


@login_required
def month(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except (TypeError, ValueError):
        year, month = today.year, today.month
    year = max(1, min(9999, year)); month = max(1, min(12, month))
    grid = services.month_calendar(year, month)
    prev_month = (today.replace(day=1))  # nav targets
    prev = (month - 1 or 12); prev_year = year - (1 if month == 1 else 0)
    nxt = (month + 1 if month < 12 else 1); next_year = year + (1 if month == 12 else 0)
    return render(request, "calendar/month.html", {
        "grid": grid, "year": year, "month": month, "page_title": "Calendar",
        "prev_year": prev_year, "prev_month": prev, "next_year": next_year, "next_month": nxt,
        "staff": Staff.objects.filter(active=True), "services": Service.objects.all(),
        "recurrence_choices": CalendarEvent.Recurrence.choices,
    })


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
