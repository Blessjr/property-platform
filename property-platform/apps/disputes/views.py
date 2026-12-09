from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from apps.accounts.permissions import AdminRequiredMixin

from .models import Dispute


@login_required
def create(request):
    if request.method == "POST":
        description = (request.POST.get("description") or "").strip()[:2000]
        if description:
            dispute = Dispute.objects.create(
                reporter=request.user,
                listing_id=int(request.POST["listing_id"]) if request.POST.get("listing_id", "").isdigit() else None,
                order_id=int(request.POST["order_id"]) if request.POST.get("order_id", "").isdigit() else None,
                category=request.POST.get("category") or Dispute.Category.OTHER,
                title=(request.POST.get("title") or "").strip()[:200],
                description=description,
            )
            doc = request.FILES.get("evidence_file")
            if doc and doc.size <= 5 * 1024 * 1024:
                dispute.evidence_file.save(doc.name, doc, save=True)
            messages.success(request, "Report submitted. We'll investigate.")
            return redirect("disputes:detail", pk=dispute.pk)
    return render(request, "disputes/create.html", {"categories": Dispute.Category.choices, "page_title": "Report a problem"})


@login_required
def mine(request):
    return render(request, "disputes/mine.html", {"disputes": Dispute.objects.filter(reporter=request.user), "page_title": "My disputes"})


@login_required
def detail(request, pk):
    dispute = get_object_or_404(Dispute, pk=pk)
    if not (dispute.reporter_id == request.user.pk or request.user.is_platform_admin or dispute.reported_id == request.user.pk):
        raise PermissionDenied
    return render(request, "disputes/detail.html", {"dispute": dispute, "page_title": dispute.reference})


class AdminDisputeList(AdminRequiredMixin, View):
    def get(self, request):
        qs = Dispute.objects.select_related("reporter", "reported", "listing", "assigned_to").all()
        if status := request.GET.get("status"):
            qs = qs.filter(status=status)
        if category := request.GET.get("category"):
            qs = qs.filter(category=category)
        return render(request, "disputes/admin_list.html", {"disputes": qs[:200], "page_title": "Disputes & complaints"})


class AdminDisputeAction(AdminRequiredMixin, View):
    def post(self, request, pk):
        dispute = get_object_or_404(Dispute, pk=pk)
        action = request.POST.get("action", "")
        if action == "assign":
            dispute.assigned_to = request.user
        elif action == "review":
            dispute.status = Dispute.Status.UNDER_REVIEW
        elif action == "awaiting":
            dispute.status = Dispute.Status.AWAITING_EVIDENCE
        elif action == "resolve":
            dispute.status = Dispute.Status.RESOLVED
            dispute.resolution = (request.POST.get("resolution") or dispute.resolution or "Resolved.").strip()[:2000]
            dispute.resolved_at = timezone.now()
        elif action == "reject":
            dispute.status = Dispute.Status.REJECTED
            dispute.resolution = (request.POST.get("resolution") or "Rejected.").strip()[:2000]
            dispute.resolved_at = timezone.now()
        if request.POST.get("admin_note"):
            dispute.admin_note = request.POST.get("admin_note", "")[:2000]
        dispute.save()
        return redirect("disputes:admin_list")
