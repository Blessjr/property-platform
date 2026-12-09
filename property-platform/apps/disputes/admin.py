from django.contrib import admin

from .models import Dispute


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("reference", "reporter", "category", "status", "listing", "order", "assigned_to", "created_at")
    list_filter = ("status", "category", "created_at")
    search_fields = ("reference", "title", "description", "reporter__username", "reporter__email")
    readonly_fields = ("reference", "created_at", "updated_at")
