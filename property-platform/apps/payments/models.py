from __future__ import annotations

import secrets
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


def _tx_ref():
    return "PAY-" + secrets.token_hex(8).upper()


class PaymentTransaction(TimeStampedModel):
    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        PENDING = "PENDING", "Pending"
        AUTHORIZED = "AUTHORIZED", "Authorized"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        CANCELED = "CANCELED", "Canceled"
        REFUNDED = "REFUNDED", "Refunded"
        PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "Partially refunded"

    class Method(models.TextChoices):
        CARD = "CARD", "Card"
        APPLE_PAY = "APPLE_PAY", "Apple Pay"
        GOOGLE_PAY = "GOOGLE_PAY", "Google Pay"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank transfer"
        MANUAL = "MANUAL", "Manual"

    class Kind(models.TextChoices):
        ORDER = "ORDER", "Order"
        PROPERTY = "PROPERTY", "Property"
        RENTAL = "RENTAL", "Rental"
        SUBSCRIPTION = "SUBSCRIPTION", "Subscription"
        PROMOTION = "PROMOTION", "Promotion"
        COMMISSION = "COMMISSION", "Commission"

    reference = models.CharField(max_length=40, unique=True, default=_tx_ref)
    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, null=True, blank=True, related_name="gateway_payments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payment_transactions")
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[])
    amount_refunded = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=3, default="AED")
    method = models.CharField(max_length=16, choices=Method.choices, default=Method.MANUAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.ORDER)
    provider = models.CharField(max_length=40, blank=True, help_text="stripe / paypal / checkout / ngenius / ...")
    provider_reference = models.CharField(max_length=200, blank=True)
    checkout_url = models.URLField(blank=True)
    idempotency_key = models.CharField(max_length=120, blank=True, unique=True, null=True)
    receipt_url = models.URLField(blank=True)
    receipt_number = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "kind"]), models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.reference} {self.amount} {self.currency} {self.get_status_display()}"


class Refund(TimeStampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        REFUNDED = "REFUNDED", "Refunded"

    transaction = models.ForeignKey(PaymentTransaction, on_delete=models.CASCADE, related_name="refunds")
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[])
    reason = models.TextField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    provider_reference = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Refund {self.amount} on {self.transaction.reference}"


class Receipt(TimeStampedModel):
    transaction = models.OneToOneField(PaymentTransaction, on_delete=models.CASCADE, related_name="receipt")
    receipt_number = models.CharField(max_length=120, unique=True)
    issued_to = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="AED")
    line_items = models.JSONField(default=list, blank=True)

    def __str__(self):
        return self.receipt_number
