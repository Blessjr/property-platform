from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory
from django.utils import timezone

from apps.core.middleware import BrowserTimezoneMiddleware


def test_browser_timezone_is_active_for_request_and_deactivated_afterward():
    request = RequestFactory().get("/")
    request.COOKIES["browser_timezone"] = "America/New_York"
    middleware = BrowserTimezoneMiddleware(
        lambda req: HttpResponse(timezone.get_current_timezone_name())
    )

    response = middleware(request)

    assert response.content == b"America/New_York"
    assert "Cookie" in response.headers["Vary"]
    assert timezone.get_current_timezone_name() == settings.TIME_ZONE


def test_invalid_browser_timezone_uses_configured_default():
    request = RequestFactory().get("/")
    request.COOKIES["browser_timezone"] = "Invalid/Timezone"
    middleware = BrowserTimezoneMiddleware(
        lambda req: HttpResponse(timezone.get_current_timezone_name())
    )

    response = middleware(request)

    assert response.content.decode() == settings.TIME_ZONE
