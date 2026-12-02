from django.contrib import admin

from .models import ContactMessage, Inquiry


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "listing", "channel", "created_at")
    list_filter = ("channel",)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("user", "name", "email", "subject", "message", "created_at", "updated_at")
