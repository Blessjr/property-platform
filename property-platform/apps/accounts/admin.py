from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import OwnerProfile, User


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
