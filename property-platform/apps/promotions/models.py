"""Promotions, advertising, campaigns, featured/sponsored + commission tracking."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Promotion(TimeStampedModel):
    class Type(models.TextChoices):
        FEATURED = "FEATURED", "Featured listing"
        BOOST = "BOOST", "Listing boost"
        SPONSORED = "SPONSORED", "Sponsored advertisement"
        DISCOUNT = "DISCOUNT", "Discount campaign"
        BANNER = "BANNER", "Promotional banner"
        CAMPAIGN = "CAMPAIGN", "Campaign"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SCHEDULED = "SCHEDULED", "Scheduled"
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        ENDED = "ENDED", "Ended"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="promotions")
    listing = models.ForeignKey("listings.Listing", on_delete=models.SET_NULL, null=True, blank=True, related_name="promotions")
    title = models.CharField(max_length=200)
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.FEATURED)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"), validators=[])
    budget = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    spent = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=3, default="AED")
    note = models.TextField(blank=True, max_length=500)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.get_type_display()})"

    @property
    def is_active(self):
        from django.utils import timezone

        now = timezone.now()
        if self.status != self.Status.ACTIVE:
            return False
        if self.starts_at and self.starts_at > now:
            return False
        if self.ends_at and self.ends_at < now:
            return False
        return True


class Commission(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        EARNED = "EARNED", "Earned"
        PAID = "PAID", "Paid"

    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, null=True, blank=True, related_name="commissions")
    listing = models.ForeignKey("listings.Listing", on_delete=models.SET_NULL, null=True, blank=True, related_name="commissions")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="commissions")
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("2.00"), help_text="Percent.")
    currency = models.CharField(max_length=3, default="AED")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Commission {self.amount} {self.currency} ({self.get_status_display()})"
