from django.urls import path

from apps.finance.views import FinancialOverviewView

from .admin import views as admin_views
from .client import views as client_views
from .owner import views as owner_views

app_name = "dashboard"

urlpatterns = [
    path("", client_views.index, name="index"),
    # Everyone (client area)
    path("me/", client_views.overview, name="client_home"),
    # Owner
    path("owner/", owner_views.OwnerOverview.as_view(), name="owner_home"),
    path("users/", owner_views.UserManagementView.as_view(), name="user_management"),
    path("audit/", owner_views.AuditLogView.as_view(), name="audit_log"),
    path("users/create-owner/", owner_views.OwnerAccountCreateView.as_view(), name="owner_account_create"),
    path("users/<int:pk>/status/", owner_views.UserStatusView.as_view(), name="user_status"),
    path("platform/", owner_views.OwnerOverview.as_view(), name="platform_home"),
    path("listings/", owner_views.OwnerListingList.as_view(), name="owner_listings"),
    path("listings/new/", owner_views.ListingCreateView.as_view(), name="owner_listing_create"),
    path("listings/<int:pk>/edit/", owner_views.ListingUpdateView.as_view(), name="owner_listing_edit"),
    path("listings/<int:pk>/status/", owner_views.ListingStatusView.as_view(), name="listing_status"),
    # Professional image management (owner + platform admin workspaces)
    path("listings/<int:pk>/images/cover/", owner_views.ListingImageCoverView.as_view(), name="listing_image_cover"),
    path("listings/<int:pk>/images/move/", owner_views.ListingImageMoveView.as_view(), name="listing_image_move"),
    path("images/<int:pk>/alt/", owner_views.ListingImageAltView.as_view(), name="listing_image_alt"),
    path("images/<int:pk>/delete/", owner_views.ListingImageDeleteView.as_view(), name="listing_image_delete"),
    path("social/", owner_views.SocialLinksView.as_view(), name="owner_social"),
    path("settings/website/", owner_views.WebsiteSettingsView.as_view(), name="website_settings"),
    path("social/<int:pk>/delete/", owner_views.SocialLinkDeleteView.as_view(), name="owner_social_delete"),
    path("inquiries/", owner_views.OwnerInquiryList.as_view(), name="owner_inquiries"),
    # Admin
    path("admin/", admin_views.OperationsOverview.as_view(), name="admin_home"),
    path("admin/inquiries/", admin_views.InquiryManagement.as_view(), name="admin_inquiries"),
    path("admin/crm/", admin_views.CRMView.as_view(), name="crm"),
    path("admin/crm/create/", admin_views.LeadCreateView.as_view(), name="crm_create"),
    path("admin/crm/<int:pk>/act/", admin_views.LeadActionView.as_view(), name="crm_act"),
    path("admin/crm/export/", admin_views.leads_export_csv, name="crm_export"),
    path("admin/support/", admin_views.ContactSupport.as_view(), name="support"),
    path("admin/support/<int:pk>/status/", admin_views.ContactMessageStatusView.as_view(), name="support_status"),
    path("admin/financial/", FinancialOverviewView.as_view(), name="financial_reports"),
    path("moderation/", admin_views.ModerationQueue.as_view(), name="moderation"),
    path("moderation/<int:pk>/feature/", admin_views.ToggleFeaturedView.as_view(), name="toggle_featured"),
]
