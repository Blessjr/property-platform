"""Team management + permissions for business (multi-seller / owner-agent) accounts."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel

ALL_PERMISSIONS = [
    "listings.manage",
    "listings.publish",
    "listings.delete",
    "inquiries.view",
    "inquiries.respond",
    "appointments.manage",
    "orders.view",
    "orders.manage",
    "inventory.manage",
    "inventory.view",
    "customers.view",
    "customers.export",
    "finance.view",
    "payments.view",
    "promotions.manage",
    "reports.view",
    "team.manage",
    "settings.manage",
]

ROLE_PERMISSIONS = {
    "BUSINESS_OWNER": ALL_PERMISSIONS,
    "MANAGER": [p for p in ALL_PERMISSIONS if p not in ("team.manage", "settings.manage")],
    "SALES_AGENT": ["listings.view", "inquiries.view", "inquiries.respond", "appointments.manage", "customers.view"],
    "INVENTORY_MANAGER": ["inventory.view", "inventory.manage", "orders.view", "listings.manage"],
    "CUSTOMER_SUPPORT_AGENT": ["inquiries.view", "inquiries.respond", "customers.view", "messaging.respond", "appointments.manage"],
}


class TeamMember(TimeStampedModel):
    class Role(models.TextChoices):
        BUSINESS_OWNER = "BUSINESS_OWNER", "Business owner"
        MANAGER = "MANAGER", "Manager"
        SALES_AGENT = "SALES_AGENT", "Sales agent"
        INVENTORY_MANAGER = "INVENTORY_MANAGER", "Inventory manager"
        CUSTOMER_SUPPORT_AGENT = "CUSTOMER_SUPPORT_AGENT", "Customer support agent"

    organization = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="memberships")
    invited_email = models.EmailField(blank=True)
    role = models.CharField(max_length=24, choices=Role.choices, default=Role.SALES_AGENT)
    permissions = models.JSONField(default=list, blank=True, help_text="Extra granted permissions; empty uses role defaults.")
    active = models.BooleanField(default=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    class Meta:
        ordering = ["role", "invited_email"]
        constraints = [
            models.UniqueConstraint(fields=("organization", "user"), name="unique_team_member_per_org", condition=models.Q(user__isnull=False))
        ]

    def __str__(self):
        return f"{self.invited_email or (self.user and self.user.get_username())} ({self.role})"

    def effective_permissions(self) -> list[str]:
        base = list(ROLE_PERMISSIONS.get(self.role, []))
        extra = list(self.permissions or [])
        return sorted(set(base) | set(extra))

    def has_permission(self, permission: str) -> bool:
        return bool(self.active and permission in self.effective_permissions())
