from datetime import date, timedelta

from django.contrib import messages
from django.contrib.admin.models import CHANGE, LogEntry
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, TemplateView

from apps.accounts.models import User
from apps.accounts.permissions import AdminRequiredMixin
from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.assistant.services.moderation import review_listing
from apps.core.mixins import PageTitleMixin
from apps.finance.models import FinancialRecord
from apps.inquiries.models import ContactMessage, Inquiry
from apps.listings.models import Listing
from apps.listings.services.map import map_properties_for


class OperationsOverview(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/admin/overview.html"
    page_title = "Operations overview"

    def get_context_data(self, **kwargs):
        from apps.dashboard.admin.services import filtered_listing_analytics, monitoring_snapshot

        context = super().get_context_data(**kwargs)

        period = self.request.GET.get("range", "30d")
        if period not in ("7d", "30d", "90d", "12m", "custom"):
            period = "30d"
        today = timezone.localdate()
        end_date = today
        start_date = None
        if period == "7d":
            start_date = end_date - timedelta(days=6)
        elif period == "30d":
            start_date = end_date - timedelta(days=29)
        elif period == "90d":
            start_date = end_date - timedelta(days=89)
        elif period == "12m":
            start_date = end_date - timedelta(days=365)
        elif period == "custom":
            try:
                start_date = date.fromisoformat(self.request.GET.get("start", ""))
            except ValueError:
                start_date = end_date - timedelta(days=29)
            try:
                end_date = date.fromisoformat(self.request.GET.get("end", ""))
            except ValueError:
                end_date = today
            if end_date > today:
                end_date = today
            if start_date > end_date:
                start_date = end_date
        days = max((end_date - start_date).days + 1, 1) if start_date else (365 if period == "12m" else 14)
        context["monitoring"] = monitoring_snapshot(self.request.user, days=days, start_date=start_date, end_date=end_date if start_date else None)
        context["admin_period"] = period
        context["filtered_listing_analytics"] = filtered_listing_analytics(
            category=self.request.GET.get("property_type") or self.request.GET.get("category") or "",
            location=self.request.GET.get("location") or "",
            listing_type=self.request.GET.get("listing_type") or "",
        )
        context["category_choices"] = Listing.Category.choices

        map_queryset = Listing.objects.published().exclude(latitude__isnull=True).exclude(longitude__isnull=True)
        admin_property_type = self.request.GET.get("property_type") or self.request.GET.get("category") or ""
        if admin_property_type in dict(Listing.Category.choices):
            map_queryset = map_queryset.filter(category=admin_property_type)
        if self.request.GET.get("location"):
            map_queryset = map_queryset.filter(city__icontains=self.request.GET.get("location"))
        if self.request.GET.get("listing_type") in dict(Listing.Type.choices):
            map_queryset = map_queryset.filter(listing_type=self.request.GET.get("listing_type"))
        context["admin_map_properties"] = map_properties_for(map_queryset[:300], self.request.user)
        context["page_subtitle"] = "Platform-wide listings, accounts, inquiries, viewings, analytics and administration insights."
        context.update(
            {
                "user_count": User.objects.count(),
                "client_count": User.objects.filter(role=User.Role.CLIENT, is_superuser=False).count(),
                "owner_count": User.objects.filter(role=User.Role.OWNER, is_superuser=False).count(),
                "website_admin_count": User.objects.filter(role=User.Role.WEBSITE_ADMIN, is_superuser=False).count(),
                "listing_count": Listing.objects.count(),
                "published_count": Listing.objects.filter(status=Listing.Status.PUBLISHED).count(),
                "pending_count": Listing.objects.filter(status=Listing.Status.PENDING).count(),
                "inquiry_count": Inquiry.objects.count(),
                "viewing_count": Appointment.objects.count(),
                "application_count": Application.objects.count(),
                "financial_record_count": FinancialRecord.objects.count(),
                "open_support_count": ContactMessage.objects.filter(
                    status__in=(ContactMessage.Status.NEW, ContactMessage.Status.IN_PROGRESS)
                ).count(),
                "recent_inquiries": Inquiry.objects.select_related("listing", "client").order_by("-created_at")[:6],
                "recent_activity": self._recent_activity(),
            }
        )
        return context

    def _recent_activity(self):
        entries = LogEntry.objects.select_related("user", "content_type")
        if self.request.user.is_website_admin:
            entries = entries.filter(user__is_superuser=False)
        return entries.order_by("-action_time")[:8]


class InquiryManagement(AdminRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/admin/inquiries.html"
    context_object_name = "inquiries"
    page_title = "Inquiry management"
    paginate_by = 25

    def get_queryset(self):
        return Inquiry.objects.select_related("listing", "client").order_by("-created_at")


class ModerationQueue(AdminRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/admin/moderation.html"
    context_object_name = "listings"
    page_title = "Moderation"

    def get_queryset(self):
        qs = (
            Listing.objects.filter(status=Listing.Status.PENDING)
            .select_related("owner__owner_profile")
            .prefetch_related("images")
            .order_by("created_at")
        )
        items = list(qs)
        for listing in items:
            listing.flags = review_listing(listing)
        return items

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["status_counts"] = {row["status"]: row["n"] for row in Listing.objects.values("status").annotate(n=Count("id"))}
        ctx["user_counts"] = {row["role"]: row["n"] for row in User.objects.values("role").annotate(n=Count("id"))}
        return ctx


class ContactSupport(AdminRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/admin/support.html"
    context_object_name = "contact_messages"
    page_title = "Support"
    paginate_by = 25

    def get_queryset(self):
        return ContactMessage.objects.select_related("user").order_by("-created_at")


class ContactMessageStatusView(AdminRequiredMixin, View):
    def post(self, request, pk):
        contact_message = get_object_or_404(ContactMessage, pk=pk)
        status = request.POST.get("status", "")
        if status not in ContactMessage.Status.values:
            messages.error(request, "Choose a valid support status.")
            return redirect("dashboard:support")
        contact_message.status = status
        contact_message.save(update_fields=["status", "updated_at"])
        LogEntry.objects.log_actions(
            user_id=request.user.pk,
            queryset=ContactMessage.objects.filter(pk=contact_message.pk),
            action_flag=CHANGE,
            change_message=f"Updated support request status to {status}.",
        )
        messages.success(request, f"Support request marked {contact_message.get_status_display().lower()}.")
        return redirect("dashboard:support")


class ToggleFeaturedView(AdminRequiredMixin, View):
    def post(self, request, pk):
        listing = get_object_or_404(Listing, pk=pk)
        listing.featured = not listing.featured
        listing.save(update_fields=["featured", "updated_at"])
        LogEntry.objects.log_actions(
            user_id=request.user.pk,
            queryset=Listing.objects.filter(pk=listing.pk),
            action_flag=CHANGE,
            change_message=f"{'Featured' if listing.featured else 'Unfeatured'} listing.",
        )
        messages.success(request, f"“{listing.title}” {'is now featured' if listing.featured else 'is no longer featured'}.")
        return redirect(request.POST.get("next") or "dashboard:moderation")


# ------------------------------- CRM leads -------------------------------
from django.http import HttpResponse  # noqa: E402

from apps.inquiries.models import Lead  # noqa: E402


class CRMView(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/admin/crm.html"
    page_title = "CRM leads"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = Lead.objects.select_related("listing", "assigned_to", "client").all()
        if status := (self.request.GET.get("status") or "").strip():
            qs = qs.filter(status=status)
        if priority := (self.request.GET.get("priority") or "").strip():
            qs = qs.filter(priority=priority)
        if assigned := (self.request.GET.get("assigned") or "").strip():
            qs = qs.filter(assigned_to_id=assigned) if assigned.isdigit() else qs.filter(assigned_to__isnull=True)
        if q := (self.request.GET.get("q") or "").strip():
            qs = qs.filter(name__icontains=q) | qs.filter(email__icontains=q) | qs.filter(phone__icontains=q)
        ctx["leads"] = qs[:200]
        ctx["status_choices"] = Lead.Status.choices
        ctx["priority_choices"] = Lead.Priority.choices
        ctx["admins"] = User.objects.filter(is_staff=True) | User.objects.filter(is_superuser=True)
        ctx["lead_status_counts"] = {row["status"]: row["n"] for row in Lead.objects.values("status").annotate(n=Count("id"))}
        return ctx


class LeadCreateView(AdminRequiredMixin, View):
    def post(self, request):
        name = (request.POST.get("name") or "").strip()[:120]
        if name:
            Lead.objects.create(
                name=name,
                email=(request.POST.get("email") or "").strip()[:254],
                phone=(request.POST.get("phone") or "").strip()[:30],
                source=(request.POST.get("source") or "MANUAL").strip()[:30],
                category=(request.POST.get("category") or "").strip()[:30],
                priority=request.POST.get("priority") or Lead.Priority.NORMAL,
            )
            messages.success(request, "Lead created.")
        return redirect("dashboard:crm")


class LeadActionView(AdminRequiredMixin, View):
    def post(self, request, pk):
        lead = get_object_or_404(Lead, pk=pk)
        action = request.POST.get("action", "")
        if action == "assign":
            assigned = request.POST.get("assigned_to", "")
            lead.assigned_to = User.objects.filter(pk=assigned).first() if assigned.isdigit() else None
        elif action == "status":
            status = request.POST.get("status", "")
            if status in Lead.Status.values:
                lead.status = status
                lead.converted = status == Lead.Status.CONVERTED
            else:
                messages.error(request, "Invalid status.")
                return redirect("dashboard:crm")
        elif action == "priority":
            priority = request.POST.get("priority", "")
            if priority in Lead.Priority.values:
                lead.priority = priority
        elif action == "note":
            note = (request.POST.get("note") or "").strip()
            if note:
                stamp = timezone.now().strftime("%Y-%m-%d %H:%M")
                lead.notes = (lead.notes + f"\n[{stamp}] {note}").strip()[:5000]
        elif action == "followup":
            raw = request.POST.get("follow_up_at", "")
            if raw:
                from django.utils.dateparse import parse_datetime

                lead.follow_up_at = parse_datetime(raw)
        lead.save()
        return redirect("dashboard:crm")


def leads_export_csv(request):
    """CSV export of leads. `AdminRequiredMixin`-protected wrapper."""
    import csv

    if not (request.user.is_authenticated and (request.user.is_website_admin or request.user.is_superuser)):
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="leads.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["name", "email", "phone", "source", "category", "status", "priority", "assigned_to", "follow_up_at", "listing", "created_at", "notes"]
    )
    for lead in Lead.objects.select_related("assigned_to", "listing").iterator():
        writer.writerow(
            [
                lead.name,
                lead.email,
                lead.phone,
                lead.source,
                lead.category,
                lead.status,
                lead.priority,
                lead.assigned_to.get_username() if lead.assigned_to else "",
                lead.follow_up_at.isoformat() if lead.follow_up_at else "",
                lead.listing.title if lead.listing else "",
                lead.created_at.isoformat(),
                (lead.notes or "").replace("\n", " "),
            ]
        )
    return response
