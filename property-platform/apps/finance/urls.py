from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path("owner/", views.OwnerFinancialReportView.as_view(), name="owner_report"),
    path("owner/records/new/", views.OwnerFinancialRecordCreateView.as_view(), name="owner_record_create"),
]
