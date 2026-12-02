from django.contrib import messages
from django.contrib.admin.models import CHANGE, LogEntry
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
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


class OperationsOverview(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/admin/overview.html"
    page_title = "Operations overview"

    def get_context_data(self, **kwargs):
        from apps.dashboard.admin.services import monitoring_snapshot

        context = super().get_context_data(**kwargs)
        context["monitoring"] = monitoring_snapshot(self.request.user)
        context.update({
            "user_count": User.objects.count(),
            "client_count": User.objects.filter(role=User.Role.CLIENT, is_superuser=False).count(),
            "owner_count": User.objects.filter(role=User.Role.OWNER, is_superuser=False).count(),
            "website_admin_count": User.objects.filter(
                role=User.Role.WEBSITE_ADMIN, is_superuser=False
            ).count(),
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
            "recent_inquiries": Inquiry.objects.select_related("listing", "client").order_by(
                "-created_at"
            )[:6],
            "recent_activity": self._recent_activity(),
        })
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
        ctx["status_counts"] = {
            row["status"]: row["n"] for row in Listing.objects.values("status").annotate(n=Count("id"))
        }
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
