import pytest

from apps.team import services
from apps.team.models import TeamMember


@pytest.mark.django_db
def test_invite_assign_permissions_disable(owner, make_user):
    staff = make_user("sales1")
    staff.email = "sales1@example.com"
    staff.save()
    member = services.invite_member(owner, staff.email, TeamMember.Role.SALES_AGENT, invited_by=owner)
    member.refresh_from_db()
    assert member.user == staff
    assert member.role == "SALES_AGENT"
    assert member.has_permission("inquiries.view")
    assert not member.has_permission("inventory.manage")
    assert not member.has_permission("team.manage")

    services.assign_role(member, TeamMember.Role.MANAGER)
    member.refresh_from_db()
    assert member.has_permission("orders.manage")

    # grant/revoke an extra permission not in the SALES_AGENT base
    services.assign_role(member, TeamMember.Role.SALES_AGENT)
    member.refresh_from_db()
    services.grant_permission(member, "team.manage")
    member.refresh_from_db()
    assert member.has_permission("team.manage")
    services.revoke_permission(member, "team.manage")
    member.refresh_from_db()
    assert not member.has_permission("team.manage")

    assert services.has_permission(staff, owner, "inquiries.view")
    services.disable_member(member)
    member.refresh_from_db()
    assert member.active is False
    assert not services.has_permission(staff, owner, "inquiries.view")
