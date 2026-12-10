from django.conf import settings

from apps.core.models import SiteSettings


def _active_announcements():
    try:
        from apps.content.models import Announcement

        return [a for a in Announcement.objects.filter(active=True) if a.is_active][:5]
    except Exception:
        return []


def _active_banners():
    try:
        from apps.content.models import Banner

        return [b for b in Banner.objects.filter(active=True).order_by("order") if b.is_active][:5]
    except Exception:
        return []


def site_config(request):
    site = SiteSettings.objects.filter(pk=1).first()
    return {
        # United Arab Emirates / Dubai regulatory + localisation context.
        "PLATFORM_REGION": settings.PLATFORM_REGION,
        "PLATFORM_COUNTRY": settings.PLATFORM_COUNTRY,
        "DEFAULT_CURRENCY": settings.DEFAULT_CURRENCY,
        "CURRENCY_NAME": settings.CURRENCY_NAME,
        "UAE_CALLING_CODE": settings.UAE_CALLING_CODE,
        "REGULATOR_NAME": settings.REGULATOR_NAME,
        "REGULATOR_URL": settings.REGULATOR_URL,
        "RERA_DISCLAIMER": settings.RERA_DISCLAIMER,
        "DLD_REGISTRATION_NOTE": settings.DLD_REGISTRATION_NOTE,
        "DLD_FEE_NOTE": settings.DLD_FEE_NOTE,
        "PRIVACY_LAW_NAME": settings.PRIVACY_LAW_NAME,
        "ACCESSIBILITY_STANDARD": settings.ACCESSIBILITY_STANDARD,
        "SITE_NAME": site.site_name if site else settings.SITE_NAME,
        "SINGLE_OWNER_MODE": getattr(settings, "SINGLE_OWNER_MODE", True),
        "MULTI_SELLER_MODE": not getattr(settings, "SINGLE_OWNER_MODE", True),
        "SITE_LOGO_URL": site.logo.url if site and site.logo else "",
        "ACTIVE_ANNOUNCEMENTS": _active_announcements(),
        "ACTIVE_BANNERS": _active_banners(),
        "SITE_CONTACT_EMAIL": site.contact_email if site else "",
        "SITE_CONTACT_PHONE": site.contact_phone if site else "",
        "SITE_CONTACT_ADDRESS": site.contact_address if site else "",
        "SITE_CONTACT_LINKS": (
            [
                (label, value)
                for label, value in (
                    ("WhatsApp", site.whatsapp_url),
                    ("Facebook", site.facebook_url),
                    ("TikTok", site.tiktok_url),
                    ("Instagram", site.instagram_url),
                    ("LinkedIn", site.linkedin_url),
                )
                if value
            ]
            if site
            else []
        ),
    }


def superadmin_dashboard(request):
    match = request.resolver_match
    if not request.user.is_superuser or match is None or match.namespace != "admin" or match.url_name != "index":
        return {}

    from django.contrib.admin.models import LogEntry

    from apps.accounts.models import User
    from apps.applications.models import Application
    from apps.appointments.models import Appointment
    from apps.inquiries.models import Inquiry
    from apps.listings.models import Listing

    return {
        "platform_user_count": User.objects.count(),
        "platform_client_count": User.objects.filter(role=User.Role.CLIENT, is_superuser=False).count(),
        "platform_owner_count": User.objects.filter(role=User.Role.OWNER, is_superuser=False).count(),
        "platform_website_admin_count": User.objects.filter(role=User.Role.WEBSITE_ADMIN, is_superuser=False).count(),
        "platform_superadmin_count": User.objects.filter(is_superuser=True).count(),
        "platform_listing_count": Listing.objects.count(),
        "active_listing_count": Listing.objects.filter(status=Listing.Status.PUBLISHED).count(),
        "pending_listing_count": Listing.objects.filter(status=Listing.Status.PENDING).count(),
        "platform_inquiry_count": Inquiry.objects.count(),
        "platform_viewing_count": Appointment.objects.count(),
        "platform_application_count": Application.objects.count(),
        "monitoring": __import__("apps.dashboard.admin.services", fromlist=["monitoring_snapshot"]).monitoring_snapshot(request.user),
        "superadmin_recent_activity": (LogEntry.objects.select_related("user", "content_type").order_by("-action_time")[:12]),
    }
