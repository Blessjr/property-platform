from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.permissions import OwnerRequiredMixin
from django.views import View

from . import services
from .models import Promotion


@login_required
def promotion_list(request):
    promos = Promotion.objects.filter(owner=request.user) if not request.user.is_platform_admin else Promotion.objects.all()
    return render(request, "promotions/list.html", {"promotions": promos, "types": Promotion.Type.choices, "page_title": "Promotions"})


@login_required
@require_POST
def promotion_create(request):
    title = (request.POST.get("title") or "").strip()[:200] or "Promotion"
    ptype = request.POST.get("type") or Promotion.Type.FEATURED
    promo = Promotion.objects.create(
        owner=request.user,
        title=title,
        type=ptype if ptype in Promotion.Type.values else Promotion.Type.FEATURED,
        listing_id=int(request.POST["listing_id"]) if request.POST.get("listing_id", "").isdigit() else None,
        discount_percent=request.POST.get("discount_percent") or 0,
        budget=request.POST.get("budget") or 0,
        note=(request.POST.get("note") or "").strip()[:500],
    )
    if request.POST.get("starts_at"):
        from django.utils.dateparse import parse_datetime

        promo.starts_at = parse_datetime(request.POST["starts_at"]); promo.save(update_fields=["starts_at"])
    if request.POST.get("ends_at"):
        from django.utils.dateparse import parse_datetime

        promo.ends_at = parse_datetime(request.POST["ends_at"]); promo.save(update_fields=["ends_at"])
    messages.success(request, "Promotion created.")
    return redirect("promotions:list")


@login_required
@require_POST
def promotion_activate(request, pk):
    promo = get_object_or_404(Promotion, pk=pk)
    if promo.owner_id != request.user.pk and not request.user.is_platform_admin:
        raise PermissionDenied
    services.activate(request.user, promo)
    return redirect("promotions:list")


@login_required
@require_POST
def promotion_end(request, pk):
    promo = get_object_or_404(Promotion, pk=pk)
    if promo.owner_id != request.user.pk and not request.user.is_platform_admin:
        raise PermissionDenied
    services.end(request.user, promo)
    return redirect("promotions:list")
