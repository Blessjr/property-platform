"""Automated fraud detection + scoring + flags for admin review (not auto-punishment)."""

from __future__ import annotations

from django.db import models

from apps.core.models import TimeStampedModel


class FraudFlag(TimeStampedModel):
    class Reason(models.TextChoices):
        DUPLICATE = "DUPLICATE", "Duplicate advertisement"
        REUSED_IMAGE = "REUSED_IMAGE", "Reused image"
        SUSPICIOUS_PRICING = "SUSPICIOUS_PRICING", "Suspicious pricing"
        MISLEADING = "MISLEADING", "Misleading description"
        SPAM = "SPAM", "Spam"
        UNUSUAL_ACCOUNT = "UNUSUAL_ACCOUNT", "Unusual account behavior"
        SUSPICIOUS_TRANSACTION = "SUSPICIOUS_TRANSACTION", "Suspicious transaction"
        FRAUD_REPORTS = "FRAUD_REPORTS", "Repeated fraudulent reports"
        OTHER = "OTHER", "Other"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        REVIEWING = "REVIEWING", "Reviewing"
        CLEARED = "CLEARED", "Cleared"
        CONFIRMED = "CONFIRMED", "Confirmed"
        ACTIONED = "ACTIONED", "Actioned"

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, null=True, blank=True, related_name="fraud_flags")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, null=True, blank=True, related_name="fraud_flags")
    reason = models.CharField(max_length=24, choices=Reason.choices, default=Reason.OTHER)
    severity = models.CharField(max_length=8, choices=Severity.choices, default=Severity.MEDIUM)
    score = models.PositiveIntegerField(default=50, help_text="0-100 risk score; not proof.")
    details = models.TextField(blank=True, max_length=2000)
    evidence = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    auto_suspended = models.BooleanField(default=False, help_text="Admin review triggered, not a verdict.")

    class Meta:
        ordering = ["-created_at", "-score"]
        indexes = [models.Index(fields=["status", "reason"])]

    def __str__(self):
        return f"{self.get_reason_display()} {self.listing_id or self.user_id} ({self.score})"
