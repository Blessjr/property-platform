from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.listings.models import Listing

from . import services
from .forms import VisitRequestForm
from .models import Appointment


def _error_text(exc):
    return "; ".join(exc.messages) if hasattr(exc, "messages") else (str(exc) or "You are not allowed to do that.")


@login_required
@never_cache
def mine(request):
    """Visits I requested as a client."""
    items = Appointment.objects.filter(client=request.user).select_related("listing", "listing__owner__owner_profile")
    return render(request, "appointments/mine.html", {"appointments": items, "page_title": "Viewing appointments"})


@login_required
def incoming(request):
    """Visit requests for my listings; site owners can review all requests."""
    if not request.user.can_publish:
        raise PermissionDenied
    qs = Appointment.objects.select_related("listing", "client")
    if not request.user.is_platform_admin:
        qs = qs.filter(listing__owner=request.user)
    return render(request, "appointments/incoming.html", {"appointments": qs, "page_title": "Visit requests"})


@login_required
@require_POST
def request_visit(request, listing_id):
    listing = get_object_or_404(Listing.objects.published(), pk=listing_id)
    form = VisitRequestForm(request.POST)
    if form.is_valid():
        try:
            services.request_visit(listing, request.user, form.cleaned_data["scheduled_for"], form.cleaned_data["note"])
            messages.success(request, "Visit requested. The owner will confirm or propose another time.")
            return redirect("appointments:mine")
        except ValidationError as exc:
            messages.error(request, _error_text(exc))
    else:
        messages.error(request, "Please choose a valid date and time.")
    return redirect(listing.get_absolute_url())


@login_required
@require_POST
def act(request, pk):
    appointment = get_object_or_404(Appointment.objects.select_related("listing"), pk=pk)
    try:
        services.change(appointment, request.POST.get("action", ""), request.user, request.POST.get("owner_note", ""))
        messages.success(request, "Updated.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, _error_text(exc))
    is_owner = request.user.pk == appointment.listing.owner_id or request.user.is_platform_admin
    return redirect("appointments:incoming" if is_owner and request.POST.get("from") == "owner" else "appointments:mine")
