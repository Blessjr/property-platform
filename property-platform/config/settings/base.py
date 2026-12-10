"""Settings shared by every environment. Environment-specific files import from here."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(int(default))).strip().lower() in ("1", "true", "yes", "on")


def env_list(name, default=""):
    return [x.strip() for x in os.environ.get(name, default).split(",") if x.strip()]


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = False
ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    "localhost,127.0.0.1",
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "apps.core",
    "apps.accounts",
    "apps.listings",
    "apps.social",
    "apps.inquiries",
    "apps.assistant",
    "apps.dashboard",
    "apps.notifications",
    "apps.messaging",
    "apps.appointments",
    "apps.applications",
    "apps.finance",
    "apps.orders",
    "apps.payments",
    "apps.promotions",
    "apps.calendar",
    "apps.content",
    "apps.monitoring",
    "apps.fraud",
    "apps.recommendations",
    "apps.currency",
    "apps.disputes",
    "apps.team",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "apps.core.middleware.RoleWorkspaceMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "apps.core.middleware.RoleAwareSessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "apps.core.middleware.BrowserTimezoneMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.SuperuserOnlyAdminMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site_config",
                "apps.core.context_processors.superadmin_dashboard",
                "apps.notifications.context_processors.badges",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DATABASE_PATH", str(BASE_DIR / "db.sqlite3")),
    }
}

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:index"
LOGOUT_REDIRECT_URL = "listings:list"
# Session identifiers are role-specific so multiple role workspaces can stay signed in.
SESSION_COOKIE_DOMAIN = None
CSRF_COOKIE_DOMAIN = None
CSRF_USE_SESSIONS = True

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalisation
# United Arab Emirates: English (default) + Arabic (official), Arabic served with RTL layout.
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("ar", "العربية"), ("fr", "Français")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "Asia/Dubai")
USE_I18N = True
USE_TZ = True

# Static & media
STATIC_URL = "/static/"
STATICFILES_DIRS = [
    BASE_DIR / "static",
    BASE_DIR / "node_modules" / "leaflet" / "dist",
]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", str(BASE_DIR / "media")))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Uploads
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
LISTING_MAX_IMAGES = 10
LISTING_MAX_IMAGE_MB = 5

# Email (owner notifications)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "PropertyHub <no-reply@propertyhub.local>")

# AI assistant (optional: falls back to built-in rules when no key is set)
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

# ---------------------------------------------------------------------------
# Operating mode
# ---------------------------------------------------------------------------
# `SINGLE_OWNER_MODE` (default on): one platform operator; public sign-ups are clients only.
# Set `SINGLE_OWNER_MODE=0` for `MULTI_SELLER_MODE`: public seller registration + per-seller listings.
SINGLE_OWNER_MODE = env_bool("SINGLE_OWNER_MODE", True)
MULTI_SELLER_MODE = not SINGLE_OWNER_MODE

SITE_NAME = os.environ.get("SITE_NAME", "PropertyHub")

# ---------------------------------------------------------------------------
# United Arab Emirates / Dubai localisation & regulatory configuration.
# These drive currency, country, phone and legal defaults across the platform.
# ---------------------------------------------------------------------------
DEFAULT_COUNTRY_CODE = os.environ.get("DEFAULT_COUNTRY_CODE", "AE")
DEFAULT_CURRENCY = os.environ.get("DEFAULT_CURRENCY", "AED")
CURRENCY_SYMBOL = os.environ.get("CURRENCY_SYMBOL", "AED")
CURRENCY_NAME = "United Arab Emirates Dirham"
PLATFORM_REGION = os.environ.get("PLATFORM_REGION", "Dubai, United Arab Emirates")
PLATFORM_COUNTRY = "United Arab Emirates"
PLATFORM_PHONE_COUNTRY = "AE"
UAE_CALLING_CODE = "+971"

# Dubai Land Department (DLD) / Real Estate Regulatory Agency (RERA) references.
REGULATOR_NAME = "Dubai Land Department (DLD) & Real Estate Regulatory Agency (RERA)"
REGULATOR_URL = "https://dubailand.gov.ae"
DLD_REGISTRATION_NOTE = (
    "Property transactions in Dubai are registered with the Dubai Land Department (DLD). "
    "This listing is advertised in accordance with UAE Real Estate Regulatory Agency (RERA) rules."
)
# RERA-compliant advertising disclaimer shown on every listing and public page.
RERA_DISCLAIMER = (
    "The information provided is for marketing purposes only and does not constitute an offer or contract. "
    "Prices and availability are subject to change without notice. Final registration is completed with the "
    "Dubai Land Department (DLD). Confirm details directly with the publisher before any commitment."
)
# Standard agency fee note for Dubai (transparent, RERA-compliant).
DLD_FEE_NOTE = (
    "Buyers in Dubai pay a 4% DLD registration fee; rentals are subject to a 5% annual land rent and 2% administration fee where applicable."
)

# Privacy / legal pages (UAE PDPL No. 45 of 2021; Federal Law No. 29 of 2006 on disability rights; WCAG 2.1 AA).
LEGAL_CONTACT_EMAIL = os.environ.get("LEGAL_CONTACT_EMAIL", "")
PRIVACY_LAW_NAME = "UAE Federal Decree-Law No. 45 of 2021 on the Protection of Personal Data"
ACCESSIBILITY_STANDARD = "Web Content Accessibility Guidelines (WCAG) 2.1 Level AA"
