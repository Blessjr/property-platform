from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.listings.models import Favorite
from apps.messaging.services import conversations_for
from apps.notifications.models import Notification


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


@login_required
def overview(request):
    user = request.user
    upcoming = (
        Appointment.objects.filter(client=user, status=Appointment.Status.CONFIRMED, scheduled_for__gte=timezone.now())
        .select_related("listing")
        .order_by("scheduled_for")
    )
    return render(
        request,
        "dashboard/client/overview.html",
        {
            "page_title": f"Welcome, {user.get_short_name() or user.get_username()}",
            "saved_count": Favorite.objects.filter(user=user).count(),
            "conversation_count": conversations_for(user).filter(client=user).count(),
            "open_visits": Appointment.objects.filter(client=user, status__in=Appointment.OPEN_STATUSES).count(),
            "next_visit": upcoming.first(),
            "open_applications": Application.objects.filter(applicant=user, status__in=Application.ACTIVE_STATUSES).count(),
            "recent_notifications": Notification.objects.filter(user=user)[:5],
        },
    )
