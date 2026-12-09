from django.contrib import admin

from .models import Commission, Promotion


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "type", "status", "starts_at", "ends_at", "budget", "spent")
    list_filter = ("type", "status", "created_at")


@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ("order", "owner", "amount", "currency", "rate", "status", "created_at")
    list_filter = ("status", "currency", "created_at")
