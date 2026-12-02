from django.contrib import admin

from .models import Review, SocialLink


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ("owner", "platform", "value", "is_primary")
    list_filter = ("platform",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Superadmin / Website Admin can read, edit, create and moderate reviews."""

    list_display = ("category", "user", "rating", "status", "created_at")
    list_filter = ("status", "category", "rating", "created_at")
    search_fields = ("body", "user__username", "user__email", "user__first_name", "user__last_name")
    list_editable = ("status",)
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
