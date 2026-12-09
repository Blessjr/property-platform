from django.contrib import messages
from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from apps.accounts.permissions import AdminRequiredMixin
from apps.core.mixins import PageTitleMixin

from .forms import FinancialRecordForm
from .models import FinancialRecord


class OwnerFinanceRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_owner


class OwnerFinancialReportView(OwnerFinanceRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/financial.html"
    page_title = "My financial records"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        records = FinancialRecord.objects.filter(owner=self.request.user).select_related("listing")
        context["financial_records"] = Paginator(records, 50).get_page(self.request.GET.get("page"))
        context["financial_summary"] = (
            records.values("currency")
            .annotate(
                transaction_count=Count("pk"),
                amount_total=Sum("amount"),
                commission_total=Sum("commission"),
                expense_total=Sum("expenses"),
            )
            .order_by("currency")
        )
        return context


class OwnerFinancialRecordCreateView(OwnerFinanceRequiredMixin, PageTitleMixin, CreateView):
    form_class = FinancialRecordForm
    template_name = "dashboard/owner/financial_record_form.html"
    page_title = "Record a completed transaction"
    success_url = reverse_lazy("finance:owner_report")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        LogEntry.objects.log_actions(
            user_id=self.request.user.pk,
            queryset=FinancialRecord.objects.filter(pk=self.object.pk),
            action_flag=ADDITION,
            change_message="Recorded a completed property transaction.",
        )
        messages.success(self.request, "Completed transaction recorded.")
        return response


class FinancialOverviewView(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/admin/financial.html"
    page_title = "Financial overview"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        records = FinancialRecord.objects.all().select_related("owner", "listing", "recorded_by")
        if self.request.user.is_superuser:
            context["financial_summary"] = (
                records.values("currency")
                .annotate(
                    transaction_count=Count("pk"),
                    amount_total=Sum("amount"),
                    commission_total=Sum("commission"),
                    expense_total=Sum("expenses"),
                )
                .order_by("currency")
            )
            context["financial_records"] = Paginator(records, 50).get_page(self.request.GET.get("page"))
        else:
            context["financial_summary"] = (
                records.values("currency")
                .annotate(
                    transaction_count=Count("pk"),
                    amount_total=Sum("amount"),
                )
                .order_by("currency")
            )
        return context
