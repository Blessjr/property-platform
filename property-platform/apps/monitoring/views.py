from django.contrib import messages
from django.shortcuts import redirect, render
from django.views import View

from apps.accounts.permissions import AdminRequiredMixin, PlatformOwnerRequiredMixin

from . import services
from .models import ErrorLog, FailedLogin


class HealthDashboard(AdminRequiredMixin, View):
    def get(self, request):
        health = services.system_health()
        recent_errors = ErrorLog.objects.all()[:15]
        recent_failed = FailedLogin.objects.all()[:15]
        backups = services.list_backups(limit=15)
        return render(
            request,
            "monitoring/health.html",
            {
                "health": health,
                "recent_errors": recent_errors,
                "recent_failed": recent_failed,
                "backups": backups,
                "page_title": "Monitoring",
            },
        )


class BackupCreateView(PlatformOwnerRequiredMixin, View):
    def post(self, request):
        backup = services.backup_database(note="manual backup from monitoring")
        if backup.status == "OK":
            messages.success(request, f"Backup created: {backup.name}")
        else:
            messages.error(request, f"Backup failed: {backup.note}")
        return redirect("monitoring:health")


class RetentionCleanupView(PlatformOwnerRequiredMixin, View):
    def post(self, request):
        try:
            days = max(1, int(request.POST.get("days", "30")))
        except ValueError:
            days = 30
        result = services.cleanup_retention(days=days)
        messages.success(request, f"Cleanup removed {result}")
        return redirect("monitoring:health")
