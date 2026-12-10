from django.contrib import admin

from .models import FraudFlag


@admin.register(FraudFlag)
class FraudFlagAdmin(admin.ModelAdmin):
    list_display = ("reason", "severity", "score", "listing", "user", "status", "created_at")
    list_filter = ("status", "reason", "severity", "created_at")
    list_editable = ("status",)
    search_fields = ("details",)
