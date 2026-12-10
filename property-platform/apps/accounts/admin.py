from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import OwnerProfile, SavedAddress, User, VerificationRequest


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Platform", {"fields": ("role", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Platform", {"fields": ("email", "role", "phone")}),)
    search_fields = ("username", "first_name", "last_name", "email")
    list_display = ("username", "email", "role", "is_staff", "is_superuser", "is_active")
    list_filter = ("role", "is_staff", "is_superuser", "is_active")


@admin.register(OwnerProfile)
class OwnerProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "user", "verified")
    list_filter = ("verified",)
    search_fields = ("display_name", "user__username")


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "scope", "doc_type", "status", "submitted_at", "reviewed_at", "reviewed_by")
    list_filter = ("status", "scope", "doc_type", "submitted_at")
    search_fields = ("user__username", "user__email", "note", "rejection_reason")
    readonly_fields = ("submitted_at", "reviewed_at", "reviewed_by")
    actions = ["approve_verification", "reject_verification"]

    @admin.action(description="Approve verification")
    def approve_verification(self, request, queryset):
        from django.utils import timezone

        for req in queryset:
            req.status = req.Status.VERIFIED
            req.reviewed_at = timezone.now()
            req.reviewed_by = request.user
            req.rejection_reason = ""
            req.save(update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason"])
            profile, _ = OwnerProfile.objects.get_or_create(user=req.user, defaults={"display_name": req.user.get_username()})
            profile.verified = True
            profile.save(update_fields=["verified"])

    @admin.action(description="Reject verification")
    def reject_verification(self, request, queryset):
        from django.utils import timezone

        for req in queryset:
            req.status = req.Status.REJECTED
            req.reviewed_at = timezone.now()
            req.reviewed_by = request.user
            req.rejection_reason = req.rejection_reason or "Rejected by administrator."
            req.save(update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason"])


@admin.register(SavedAddress)
class SavedAddressAdmin(admin.ModelAdmin):
    list_display = ("user", "label", "address", "city", "country", "is_default")
