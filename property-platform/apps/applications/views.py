from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.listings.models import Listing

from . import services
from .forms import ApplicationForm
from .models import Application


def _error_text(exc):
    return "; ".join(exc.messages) if hasattr(exc, "messages") else (str(exc) or "You are not allowed to do that.")


@login_required
def mine(request):
    items = Application.objects.filter(applicant=request.user).select_related("listing", "listing__owner__owner_profile")
    return render(request, "applications/mine.html", {"applications": items, "page_title": "My applications"})


@login_required
def incoming(request):
    if not request.user.can_publish:
        raise PermissionDenied
    qs = Application.objects.select_related("listing", "applicant")
    if not request.user.is_platform_admin:
        qs = qs.filter(listing__owner=request.user)
    return render(request, "applications/incoming.html", {"applications": qs, "page_title": "Applications received"})


@login_required
@require_POST
def apply(request, listing_id):
    listing = get_object_or_404(Listing.objects.published(), pk=listing_id)
    form = ApplicationForm(request.POST, listing=listing)
    if form.is_valid():
        data = form.cleaned_data
        try:
            services.submit(listing, request.user, data["message"], data.get("amount"), data.get("move_in_date"), data.get("occupants"))
            messages.success(request, "Application sent to the owner.")
            return redirect("applications:mine")
        except ValidationError as exc:
            messages.error(request, _error_text(exc))
    else:
        messages.error(request, "Please check your application: " + " ".join(f"{k}: {v[0]}" for k, v in form.errors.items()))
    return redirect(listing.get_absolute_url())


@login_required
@require_POST
def act(request, pk):
    application = get_object_or_404(Application.objects.select_related("listing"), pk=pk)
    try:
        services.change(application, request.POST.get("action", ""), request.user, request.POST.get("owner_note", ""))
        messages.success(request, "Updated.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, _error_text(exc))
    is_owner = request.user.pk == application.listing.owner_id or request.user.is_platform_admin
    return redirect("applications:incoming" if is_owner and request.POST.get("from") == "owner" else "applications:mine")
