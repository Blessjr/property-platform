from django.urls import path

from . import views

app_name = "monitoring"

urlpatterns = [
    path("", views.HealthDashboard.as_view(), name="health"),
    path("backup/", views.BackupCreateView.as_view(), name="backup"),
    path("cleanup/", views.RetentionCleanupView.as_view(), name="cleanup"),
]
