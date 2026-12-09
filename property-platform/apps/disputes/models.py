"""Complaint + dispute-resolution system for listings, orders, payments, delivery, seller misconduct."""

from __future__ import annotations

import secrets

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


def _ref():
    return "DSP-" + secrets.token_hex(4).upper()


class Dispute(TimeStampedModel):
    class Category(models.TextChoices):
        FRAUD = "FRAUD", "Fraudulent listing"
        FAKE = "FAKE", "Fake advertisement"
        SUSPICIOUS_VEHICLE = "SUSPICIOUS_VEHICLE", "Suspicious vehicle sale"
        COUNTERFEIT_PARTS = "COUNTERFEIT_PARTS", "Counterfeit spare parts"
        MISLEADING = "MISLEADING", "Misleading description"
        PAYMENT = "PAYMENT", "Payment dispute"
        DELIVERY = "DELIVERY", "Delivery complaint"
        SELLER_MISCONDUCT = "SELLER_MISCONDUCT", "Seller misconduct"
        CUSTOMER = "CUSTOMER", "Customer complaint"
        UNAUTHORIZED = "UNAUTHORIZED", "Unauthorized account activity"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        REPORTED = "REPORTED", "Reported"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        AWAITING_EVIDENCE = "AWAITING_EVIDENCE", "Awaiting evidence"
        RESOLVED = "RESOLVED", "Resolved"
        REJECTED = "REJECTED", "Rejected"

    reference = models.CharField(max_length=32, unique=True, default=_ref)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="disputes_opened")
    reported = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="disputes_against")
    listing = models.ForeignKey("listings.Listing", on_delete=models.SET_NULL, null=True, blank=True, related_name="disputes")
    order = models.ForeignKey("orders.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="disputes")
    category = models.CharField(max_length=22, choices=Category.choices, default=Category.OTHER)
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(max_length=2000)
    evidence = models.JSONField(default=list, blank=True, help_text="URLs or notes.")
    evidence_file = models.FileField(upload_to="disputes/", blank=True)
    status = models.CharField(max_length=18, choices=Status.choices, default=Status.REPORTED)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_disputes")
    resolution = models.TextField(blank=True, max_length=2000)
    admin_note = models.TextField(blank=True, max_length=2000)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "category"]), models.Index(fields=["reporter", "status"])]

    def __str__(self):
        return f"{self.reference} {self.get_category_display()}"
