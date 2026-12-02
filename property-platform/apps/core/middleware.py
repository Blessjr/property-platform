import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.contrib.sessions.backends.base import UpdateError
from django.contrib.sessions.exceptions import SessionInterrupted
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpResponseForbidden, HttpResponseRedirect
from django.urls import get_script_prefix, set_script_prefix
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.http import http_date


class RoleWorkspaceMiddleware:
    """Mount the existing URL tree under role prefixes and set the matching URL prefix."""

    roles = ("client", "owner", "admin")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        original_path = request.path_info
        hostname = request.get_host().split(":", 1)[0].lower()
        legacy_host_role = None
        if hostname.endswith(".localhost"):
            candidate = hostname[: -len(".localhost")]
            if candidate in self.roles:
                legacy_host_role = candidate

        role = next(
            (candidate for candidate in self.roles if original_path == f"/{candidate}" or original_path.startswith(f"/{candidate}/")),
            None,
        )
        request.workspace_role = role
        if role is None and legacy_host_role:
            target = f"/{legacy_host_role}{original_path}"
            query = request.META.get("QUERY_STRING")
            return HttpResponseRedirect(f"{target}?{query}" if query else target)
        if role is None:
            return self.get_response(request)

        prefix = f"/{role}"
        if original_path == prefix:
            query = request.META.get("QUERY_STRING")
            return HttpResponseRedirect(f"{prefix}/{f'?{query}' if query else ''}")

        path_info = original_path[len(prefix):] or "/"
        if path_info.rstrip("/") == f"/accounts/login/{role}":
            query = request.META.get("QUERY_STRING")
            target = f"{prefix}/accounts/login/"
            return HttpResponseRedirect(f"{target}?{query}" if query else target)
        if path_info == "/":
            path_info = f"/_workspace/{role}/"
        request.workspace_prefix = prefix
        request.path_info = path_info
        request.META["PATH_INFO"] = path_info
        request.META["SCRIPT_NAME"] = prefix

        previous_script_prefix = get_script_prefix()
        set_script_prefix(f"{prefix}/")
        try:
            return self.get_response(request)
        finally:
            set_script_prefix(previous_script_prefix)


class BrowserTimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        timezone_name = request.COOKIES.get("browser_timezone", "")
        if timezone_name and all(part not in ("", ".", "..") for part in timezone_name.split("/")):
            try:
                timezone.activate(ZoneInfo(timezone_name))
            except ZoneInfoNotFoundError:
                timezone.deactivate()
        else:
            timezone.deactivate()

        try:
            response = self.get_response(request)
            if timezone_name:
                patch_vary_headers(response, ("Cookie",))
            return response
        finally:
            timezone.deactivate()


class RoleAwareSessionMiddleware(SessionMiddleware):
    """Keep each role workspace's login independent on the same host."""

    @staticmethod
    def _cookie_name(request):
        role = getattr(request, "workspace_role", None)
        if role in ("client", "owner", "admin"):
            return f"{settings.SESSION_COOKIE_NAME}_{role}"
        return settings.SESSION_COOKIE_NAME

    def process_request(self, request):
        request.default_session = request.session
        request.session_cookie_name = self._cookie_name(request)
        session_key = request.COOKIES.get(request.session_cookie_name)
        request.session = self.SessionStore(session_key)

    def process_response(self, request, response):
        try:
            accessed = request.session.accessed
            modified = request.session.modified
            empty = request.session.is_empty()
        except AttributeError:
            return response

        cookie_name = getattr(request, "session_cookie_name", settings.SESSION_COOKIE_NAME)
        try:
            if cookie_name in request.COOKIES and empty:
                response.delete_cookie(
                    cookie_name,
                    path=settings.SESSION_COOKIE_PATH,
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    samesite=settings.SESSION_COOKIE_SAMESITE,
                )
                need_vary_cookie = True
            else:
                need_vary_cookie = accessed
                if (modified or settings.SESSION_SAVE_EVERY_REQUEST) and not empty:
                    if request.session.get_expire_at_browser_close():
                        max_age = None
                        expires = None
                    else:
                        max_age = request.session.get_expiry_age()
                        expires = http_date(time.time() + max_age)
                    if response.status_code < 500:
                        try:
                            request.session.save()
                        except UpdateError as exc:
                            raise SessionInterrupted(
                                "The request's session was deleted before the request completed."
                            ) from exc
                        response.set_cookie(
                            cookie_name,
                            request.session.session_key,
                            max_age=max_age,
                            expires=expires,
                            domain=settings.SESSION_COOKIE_DOMAIN,
                            path=settings.SESSION_COOKIE_PATH,
                            secure=settings.SESSION_COOKIE_SECURE or None,
                            httponly=settings.SESSION_COOKIE_HTTPONLY or None,
                            samesite=settings.SESSION_COOKIE_SAMESITE,
                        )
                        need_vary_cookie = True
            if need_vary_cookie:
                patch_vary_headers(response, ("Cookie",))
            return response
        finally:
            request.session = request.default_session


class SuperuserOnlyAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            request.path_info == "/django-admin"
            or request.path_info.startswith("/django-admin/")
        ) and request.user.is_authenticated and not request.user.is_superuser:
            return HttpResponseForbidden("Django administration is restricted to superusers.")
        return self.get_response(request)
