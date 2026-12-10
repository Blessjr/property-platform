from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.inquiries.models import Inquiry
from apps.listings.models import Favorite, Listing
from apps.listings.services.suggestions import recently_searched, recently_viewed
from apps.messaging.services import conversations_for, unread_messages_count
from apps.notifications.models import Notification
from apps.recommendations.services import recommend


@login_required
def index(request):
    """/dashboard/ sends each role to its natural landing page."""
    if request.user.is_superuser:
        return redirect("admin:index")
    if request.user.is_website_admin:
        return redirect("dashboard:admin_home")
    if request.user.is_owner:
        return redirect("dashboard:owner_home")
    return redirect("dashboard:client_home")


def _daily_series(queryset, field, days=14):
    from datetime import timedelta

    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = (
        queryset.filter(**{f"{field}__date__gte": start, f"{field}__date__lte": today})
        .annotate(day=TruncDate(field, tzinfo=timezone.get_current_timezone()))
        .values("day")
        .annotate(n=Count("id"))
        .order_by("day")
    )
    found = {row["day"]: row["n"] for row in rows}
    points = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        points.append({"date": day, "n": found.get(day, 0)})
    return points


def _series_chart(title, queryset, field):
    series = _daily_series(queryset, field)
    return {
        "title": title,
        "series": series,
        "max": max((point["n"] for point in series), default=0) or 1,
        "total": sum(point["n"] for point in series),
    }


@login_required
def overview(request):
    user = request.user
    now = timezone.now()
    published = Listing.objects.published().prefetch_related("images").select_related("owner__owner_profile")

    upcoming_query = (
        Appointment.objects.filter(client=user, status__in=Appointment.OPEN_STATUSES, scheduled_for__gte=now)
        .select_related("listing")
        .order_by("scheduled_for")
    )
    inquiries = Inquiry.objects.filter(client=user)
    recently_viewed_all = recently_viewed(request, limit=12)
    recently_viewed_items = recently_viewed_all[:4]

    charts = [
        _series_chart("Saved properties", Favorite.objects.filter(user=user), "created_at"),
        _series_chart("Inquiry activity", inquiries, "created_at"),
        _series_chart("Property viewing activity", Appointment.objects.filter(client=user), "created_at"),
    ]

    context = {
        "page_title": f"Welcome, {user.get_short_name() or user.get_username()}",
        "page_subtitle": "Your saved homes, conversations, viewings, applications and recommendations in one place.",
        "saved_count": Favorite.objects.filter(user=user).count(),
        "active_inquiries": inquiries.count(),
        "conversation_count": conversations_for(user).filter(client=user).count(),
        "open_visits": upcoming_query.count(),
        "upcoming_viewings": upcoming_query.count(),
        "next_visit": upcoming_query.filter(status=Appointment.Status.CONFIRMED).first() or upcoming_query.first(),
        "open_applications": Application.objects.filter(applicant=user, status__in=Application.ACTIVE_STATUSES).count(),
        "submitted_applications": Application.objects.filter(applicant=user, status=Application.Status.SUBMITTED).count(),
        "recently_viewed_count": len(recently_viewed_all),
        "unread_messages": unread_messages_count(user),
        "recent_notifications": Notification.objects.filter(user=user)[:5],
        "recently_viewed": recently_viewed_items,
        "recently_added": published.order_by("-created_at")[:4],
        "featured_listings": published.filter(featured=True).order_by("-created_at")[:4],
        "recommendations": recommend(user=user, request=request, limit=6),
        "recent_inquiries": inquiries.select_related("listing").order_by("-created_at")[:5],
        "recent_conversations": conversations_for(user).filter(client=user)[:5],
        "recently_searched": recently_searched(request, limit=8),
        "viewing_history": Appointment.objects.filter(client=user, status=Appointment.Status.COMPLETED, scheduled_for__lte=now)
        .select_related("listing")
        .order_by("-scheduled_for")[:5],
        "client_charts": charts,
    }
    return render(request, "dashboard/client/overview.html", context)
