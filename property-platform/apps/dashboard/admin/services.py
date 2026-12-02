"""Professional monitoring metrics for the Website Admin / Superadmin dashboard.

Pure read-only aggregation. No migrations. SQLite/Postgres friendly.
"""

from __future__ import annotations

from datetime import timedelta

from django.contrib.admin.models import LogEntry
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import User
from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.finance.models import FinancialRecord
from apps.inquiries.models import ContactMessage, Inquiry
from apps.listings.models import Listing
from apps.social.models import Review


def _daily_series(queryset, field, days=14):
    """Return list of {'date':..., 'n':...} for last `days`, zero-filled, oldest first."""
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = queryset.filter(**{f"{field}__date__gte": start}).annotate(day=TruncDate(field)).values("day").annotate(n=Count("id")).order_by("day")
    found = {row["day"]: row["n"] for row in rows}
    series = []
    for i in range(days):
        day = start + timedelta(days=i)
        series.append({"date": day, "n": found.get(day, 0)})
    return series


def _max(series):
    return max((p["n"] for p in series), default=0) or 1


def status_breakdown():
    rows = Listing.objects.values("status").annotate(n=Count("id"))
    return {row["status"]: row["n"] for row in rows}


def category_breakdown():
    rows = Listing.objects.values("category").annotate(n=Count("id")).order_by("-n")
    return list(rows)


def currency_totals():
    """Recorded finance totals grouped by currency (never converted)."""
    rows = (
        FinancialRecord.objects.values("currency")
        .annotate(
            amount=Sum("amount", default=0),
            commission=Sum("commission", default=0),
            expenses=Sum("expenses", default=0),
            n=Count("id"),
        )
        .order_by("currency")
    )
    return list(rows)


def monitoring_snapshot(user, days=14):
    now = timezone.now()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    published = Listing.objects.filter(status=Listing.Status.PUBLISHED)
    pending_listings = Listing.objects.filter(status=Listing.Status.PENDING)
    open_support = ContactMessage.objects.filter(status__in=(ContactMessage.Status.NEW, ContactMessage.Status.IN_PROGRESS))
    pending_reviews = Review.objects.filter(status=Review.Status.PENDING)
    active_listings = Listing.objects.filter(status=Listing.Status.PUBLISHED)

    # Activity series
    users_series = _daily_series(User.objects.all(), "date_joined", days)
    listings_series = _daily_series(Listing.objects.all(), "created_at", days)
    inquiries_series = _daily_series(Inquiry.objects.all(), "created_at", days)

    recent_activity = LogEntry.objects.select_related("user", "content_type").order_by("-action_time")
    if getattr(user, "is_website_admin", False) and not user.is_superuser:
        recent_activity = recent_activity.filter(user__is_superuser=False)

    last_activity = recent_activity.first()

    return {
        # Headline KPIs
        "kpis": [
            {
                "key": "users",
                "label": "Registered users",
                "value": User.objects.count(),
                "trend": User.objects.filter(date_joined__gte=week_ago).count(),
                "trend_label": "+7d",
                "href": "dashboard:user_management",
                "tone": "brand",
            },
            {
                "key": "clients",
                "label": "Clients",
                "value": User.objects.filter(role=User.Role.CLIENT, is_superuser=False).count(),
                "trend": User.objects.filter(role=User.Role.CLIENT, is_superuser=False, date_joined__gte=week_ago).count(),
                "trend_label": "+7d",
                "href": "dashboard:user_management",
                "tone": "brand",
            },
            {
                "key": "owners",
                "label": "Owners",
                "value": User.objects.filter(role=User.Role.OWNER, is_superuser=False).count(),
                "trend": None,
                "href": "dashboard:user_management",
                "tone": "brand",
            },
            {
                "key": "listings",
                "label": "Listings",
                "value": Listing.objects.count(),
                "trend": Listing.objects.filter(created_at__gte=week_ago).count(),
                "trend_label": "+7d",
                "href": "dashboard:owner_listings",
                "tone": "brand",
            },
            {
                "key": "published",
                "label": "Published",
                "value": published.count(),
                "trend": None,
                "href": "dashboard:owner_listings",
                "tone": "green",
            },
            {
                "key": "pending",
                "label": "Awaiting review",
                "value": pending_listings.count(),
                "trend": None,
                "href": "dashboard:moderation",
                "tone": "amber",
            },
            {
                "key": "inquiries",
                "label": "Inquiries",
                "value": Inquiry.objects.count(),
                "trend": Inquiry.objects.filter(created_at__gte=week_ago).count(),
                "trend_label": "+7d",
                "href": "dashboard:admin_inquiries",
                "tone": "brand",
            },
            {"key": "support", "label": "Open support", "value": open_support.count(), "trend": None, "href": "dashboard:support", "tone": "amber"},
            {"key": "viewings", "label": "Viewings", "value": Appointment.objects.count(), "trend": None, "tone": "brand"},
            {"key": "applications", "label": "Applications", "value": Application.objects.count(), "trend": None, "tone": "brand"},
            {
                "key": "reviews",
                "label": "Pending reviews",
                "value": pending_reviews.count(),
                "trend": None,
                "href": "social:owner_reviews",
                "tone": "amber",
            },
            {
                "key": "finance",
                "label": "Transactions",
                "value": FinancialRecord.objects.count(),
                "trend": None,
                "href": "dashboard:financial_reports",
                "tone": "brand",
            },
        ],
        # Period deltas
        "period": {
            "days": days,
            "new_users": User.objects.filter(date_joined__gte=month_ago).count(),
            "new_listings": Listing.objects.filter(created_at__gte=month_ago).count(),
            "new_inquiries": Inquiry.objects.filter(created_at__gte=month_ago).count(),
        },
        # Charts (CSS bar charts; no JS dependency)
        "charts": [
            {"title": "New users", "series": users_series, "max": _max(users_series), "href": "dashboard:user_management"},
            {"title": "New listings", "series": listings_series, "max": _max(listings_series), "href": "dashboard:owner_listings"},
            {"title": "New inquiries", "series": inquiries_series, "max": _max(inquiries_series), "href": "dashboard:admin_inquiries"},
        ],
        # Breakdowns
        "listing_status": status_breakdown(),
        "category_breakdown": category_breakdown(),
        "currency_totals": currency_totals(),
        # System health
        "system": {
            "now": now,
            "last_activity_at": last_activity.action_time if last_activity else None,
            "last_activity_by": last_activity.user.get_username() if last_activity and last_activity.user else None,
            "draft_listings": Listing.objects.filter(status=Listing.Status.DRAFT).count(),
            "rejected_listings": Listing.objects.filter(status=Listing.Status.REJECTED).count(),
            "closed_listings": Listing.objects.filter(status=Listing.Status.CLOSED).count(),
            "featured_listings": Listing.objects.filter(featured=True).count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "inactive_users": User.objects.filter(is_active=False).count(),
            "superadmins": User.objects.filter(is_superuser=True).count(),
            "website_admins": User.objects.filter(role=User.Role.WEBSITE_ADMIN, is_superuser=False).count(),
            "published_with_map": active_listings.exclude(latitude__isnull=True, longitude__isnull=True).count(),
            "listings_with_images": Listing.objects.filter(images__isnull=False).distinct().count(),
            "unread_support": ContactMessage.objects.filter(status=ContactMessage.Status.NEW).count(),
            "audit_events": LogEntry.objects.count(),
        },
        "recent_activity": list(recent_activity[:12]),
        "open_support": open_support.order_by("-created_at")[:5],
        "pending_listings": pending_listings.select_related("owner__owner_profile").prefetch_related("images").order_by("created_at")[:5],
        # Quick actions
        "quick_actions": [
            {"label": "Create listing", "href": "dashboard:owner_listing_create"},
            {"label": "Manage listings", "href": "dashboard:owner_listings"},
            {"label": "Moderation queue", "href": "dashboard:moderation"},
            {"label": "Inquiries", "href": "dashboard:admin_inquiries"},
            {"label": "Support", "href": "dashboard:support"},
            {"label": "Users", "href": "dashboard:user_management"},
            {"label": "Reviews", "href": "social:owner_reviews"},
            {"label": "Financial", "href": "dashboard:financial_reports"},
            {"label": "Website settings", "href": "dashboard:website_settings"},
            {"label": "Audit log", "href": "dashboard:audit_log"},
        ],
    }
