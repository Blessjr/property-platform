from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Notification
from .services import mark_all_read


@login_required
def notification_list(request):
    page = Paginator(Notification.objects.filter(user=request.user), 30).get_page(request.GET.get("page"))
    return render(request, "notifications/list.html", {"page": page, "page_title": "Notifications"})


@login_required
def open_notification(request, pk):
    """Mark one notification as read and go to what it points at."""
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.read_at:
        notification.read_at = timezone.now()
        notification.save(update_fields=["read_at", "updated_at"])
    target = notification.url if notification.url.startswith("/") else "notifications:list"
    return redirect(target)


@login_required
@require_POST
def read_all(request):
    mark_all_read(request.user)
    return redirect("notifications:list")
