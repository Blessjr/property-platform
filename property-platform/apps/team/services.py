"""Team service: invite, assign, permissions, disable."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from apps.accounts.models import User

from .models import ALL_PERMISSIONS, TeamMember


def invite_member(organization, email, role, invited_by=None):
    email = (email or "").strip().lower()
    if not email:
        raise ValidationError("An email is required.")
    user = User.objects.filter(email__iexact=email).first()
    member, _ = TeamMember.objects.update_or_create(
        organization=organization,
        user=user if user else None,
        invited_email=email if not user else "",
        defaults={"role": role, "invited_by": invited_by, "active": True},
    )
    return member


def assign_role(member, role):
    if role not in TeamMember.Role.values:
        raise ValidationError("Unknown role.")
    member.role = role
    member.save(update_fields=["role", "updated_at"])
    return member


def grant_permission(member, permission):
    if permission not in ALL_PERMISSIONS:
        raise ValidationError("Unknown permission.")
    perms = set(member.permissions or [])
    perms.add(permission)
    member.permissions = sorted(perms)
    member.save(update_fields=["permissions", "updated_at"])
    return member


def revoke_permission(member, permission):
    perms = [p for p in (member.permissions or []) if p != permission]
    member.permissions = perms
    member.save(update_fields=["permissions", "updated_at"])
    return member


def disable_member(member):
    member.active = False
    member.save(update_fields=["active", "updated_at"])
    return member


def enable_member(member):
    member.active = True
    member.save(update_fields=["active", "updated_at"])
    return member


def has_permission(user, organization, permission) -> bool:
    if not (user and user.is_authenticated):
        return False
    if user.is_superuser or user.pk == organization.pk:
        return True
    member = TeamMember.objects.filter(organization=organization, user=user, active=True).first()
    return bool(member and member.has_permission(permission))
