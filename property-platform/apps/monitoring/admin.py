from django.contrib import admin

from .models import Backup, ErrorLog, FailedLogin


@admin.register(ErrorLog)
class ErrorLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "level", "source", "message", "count")
    list_filter = ("level", "created_at", "source")
    search_fields = ("message", "source", "path", "traceback")


@admin.register(FailedLogin)
class FailedLoginAdmin(admin.ModelAdmin):
    list_display = ("created_at", "username", "ip_address", "reason")
    list_filter = ("created_at",)
    search_fields = ("username", "ip_address", "user_agent", "reason")


@admin.register(Backup)
class BackupAdmin(admin.ModelAdmin):
    list_display = ("name", "size_bytes", "status", "created_at")
    list_filter = ("status", "kind", "created_at")
