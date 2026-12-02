from django.contrib import admin

from .models import FinancialRecord


@admin.register(FinancialRecord)
class FinancialRecordAdmin(admin.ModelAdmin):
    list_display = ("listing_title", "transaction_type", "owner", "completed_on", "amount", "currency")
    list_filter = ("transaction_type", "currency", "completed_on")
    search_fields = ("listing_title", "owner__username", "note")
    readonly_fields = ("created_at", "updated_at")
