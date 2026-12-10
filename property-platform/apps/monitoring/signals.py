from django.contrib.auth.signals import user_login_failed
from django.dispatch import receiver

from .services import client_ip, record_failed_login


@receiver(user_login_failed)
def track_failed_login(sender, credentials=None, request=None, **kwargs):
    username = (credentials or {}).get("username", "")
    ip = client_ip(request) if request else None
    ua = request.META.get("HTTP_USER_AGENT", "") if request else ""
    reason = kwargs.get("reason", "")
    record_failed_login(username=username, ip_address=ip, user_agent=ua, reason=reason)
