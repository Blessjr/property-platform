from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from apps.accounts.models import User


def _record_account_access(user, request, action):
    workspace = getattr(request, "workspace_role", None) or "public"
    LogEntry.objects.log_actions(
        user_id=user.pk,
        queryset=User.objects.filter(pk=user.pk),
        action_flag=CHANGE,
        change_message=f"Signed {action} through the {workspace} workspace.",
    )


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    _record_account_access(user, request, "in")


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):
    if user is not None and user.is_authenticated:
        _record_account_access(user, request, "out")
