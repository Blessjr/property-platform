from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.core import views as core_views
from apps.inquiries import views as inquiry_views

admin.site.index_template = "admin/superadmin_index.html"

handler403 = "apps.core.views.permission_denied"
handler404 = "apps.core.views.not_found"
handler500 = "apps.core.views.server_error"

urlpatterns = [
    # Language switching (Django built-in) + UAE legal/trust pages.
    path("i18n/", include("django.conf.urls.i18n")),
    path("about/", core_views.about, name="about"),
    path("contact/", inquiry_views.contact, name="contact"),
    path("terms/", core_views.terms, name="terms"),
    path("privacy/", core_views.privacy, name="privacy"),
    path("accessibility/", core_views.accessibility, name="accessibility"),
    path("rera-disclaimer/", core_views.rera_disclaimer, name="rera_disclaimer"),
    path("django-admin/", admin.site.urls),
    path("superadmin/", core_views.superadmin_home, name="superadmin_home"),
    path("superadmin/accounts/login/", core_views.superadmin_login, name="superadmin_login"),
    path("superadmin/<path:path>", core_views.superadmin_compat, name="superadmin_compat"),
    path("_workspace/<str:workspace>/", core_views.workspace_entry, name="workspace_entry"),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("assistant/", include("apps.assistant.urls")),
    path("inquiries/", include("apps.inquiries.urls")),
    path("messages/", include("apps.messaging.urls")),
    path("visits/", include("apps.appointments.urls")),
    path("applications/", include("apps.applications.urls")),
    path("finance/", include("apps.finance.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("reviews/", include("apps.social.urls")),
    path("orders/", include("apps.orders.urls")),
    path("payments/", include("apps.payments.urls")),
    path("promotions/", include("apps.promotions.urls")),
    path("calendar/", include("apps.calendar.urls")),
    path("", include("apps.content.urls")),
    path("monitoring/", include("apps.monitoring.urls")),
    path("disputes/", include("apps.disputes.urls")),
    path("team/", include("apps.team.urls")),
    path("", include("apps.listings.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
