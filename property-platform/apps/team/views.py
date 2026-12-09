from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .models import ALL_PERMISSIONS, TeamMember


def _require_team_admin(request):
    if not request.user.is_authenticated:
        raise PermissionDenied
    # Organization = current user; only owner/manager with team.manage
    if request.user.is_superuser:
        return
    member = TeamMember.objects.filter(organization=request.user, user=request.user, active=True).first()
    if not (member and member.has_permission("team.manage")):
        raise PermissionDenied


@login_required
def team_list(request):
    _require_team_admin(request)
    members = TeamMember.objects.filter(organization=request.user).select_related("user", "invited_by")
    return render(
        request, "team/list.html", {"members": members, "roles": TeamMember.Role.choices, "all_permissions": ALL_PERMISSIONS, "page_title": "Team"}
    )


@login_required
@require_POST
def team_invite(request):
    _require_team_admin(request)
    try:
        services.invite_member(
            request.user, request.POST.get("email", ""), request.POST.get("role") or TeamMember.Role.SALES_AGENT, invited_by=request.user
        )
        messages.success(request, "Team member added.")
    except Exception as exc:  # noqa: BLE001
        messages.error(request, str(exc))
    return redirect("team:list")


@login_required
@require_POST
def team_assign_role(request, pk):
    _require_team_admin(request)
    member = get_object_or_404(TeamMember, pk=pk, organization=request.user)
    services.assign_role(member, request.POST.get("role", ""))
    return redirect("team:list")


@login_required
@require_POST
def team_disable(request, pk):
    _require_team_admin(request)
    member = get_object_or_404(TeamMember, pk=pk, organization=request.user)
    services.disable_member(member)
    return redirect("team:list")


@login_required
@require_POST
def team_permission(request, pk):
    _require_team_admin(request)
    member = get_object_or_404(TeamMember, pk=pk, organization=request.user)
    perm = request.POST.get("permission", "")
    if request.POST.get("grant") == "1":
        services.grant_permission(member, perm)
    else:
        services.revoke_permission(member, perm)
    return redirect("team:list")
