"""Spare-parts orders, inventory, payments, delivery and returns.

Real estate / vehicle listings keep inquiry + application workflows; this app
adds an order-and-delivery workflow for `CAR_SPARE_PARTS` products while
sharing the same `Listing`. No payment gateway is assumed; `Payment` records
money movements which can be reconciled (and a real processor can be wired in).
"""

from __future__ import annotations

import secrets
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel


def _reference() -> str:
    return "ORD-" + secrets.token_hex(4).upper()


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        PAID = "PAID", "Paid"
        SHIPPED = "SHIPPED", "Shipped / dispatched"
        DELIVERED = "DELIVERED", "Delivered"
        RETURN_REQUESTED = "RETURN_REQUESTED", "Return requested"
        RETURNED = "RETURNED", "Returned"
        REFUNDED = "REFUNDED", "Refunded"
        CANCELLED = "CANCELLED", "Cancelled"

    class PaymentStatus(models.TextChoices):
        UNPAID = "UNPAID", "Unpaid"
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        REFUNDED = "REFUNDED", "Refunded"
        FAILED = "FAILED", "Failed"

    class DeliveryStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        DISPATCHED = "DISPATCHED", "Dispatched"
        DELIVERED = "DELIVERED", "Delivered"
        FAILED = "FAILED", "Failed"

    reference = models.CharField(max_length=32, unique=True, default=_reference)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales_orders", null=True, blank=True)
    currency = models.CharField(max_length=3, default="AED")
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)])
    shipping = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)])
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)])
    promotion_code = models.CharField(max_length=120, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    delivery_status = models.CharField(max_length=10, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING)
    delivery_address = models.CharField(max_length=255, blank=True)
    delivery_city = models.CharField(max_length=100, blank=True, default="Dubai")
    delivery_country = models.CharField(max_length=2, blank=True, default="AE")
    notes = models.TextField(blank=True, max_length=500)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_recorded")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["client", "status"]), models.Index(fields=["seller", "status"])]

    def __str__(self):
        return f"{self.reference} ({self.get_status_display()})"

    def recompute_totals(self, save=True):
        subtotal = sum((item.line_total for item in self.items.all()), Decimal("0"))
        self.subtotal = subtotal
        shipping = self.shipping or Decimal("0")
        discount = min(self.discount or Decimal("0"), subtotal + shipping)
        self.total = max(Decimal("0"), subtotal + shipping - discount)
        if save:
            self.save(update_fields=["subtotal", "total", "updated_at"])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    listing = models.ForeignKey("listings.Listing", on_delete=models.PROTECT, related_name="order_items")
    title_snapshot = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    currency = models.CharField(max_length=3, default="AED")

    def __str__(self):
        return f"{self.quantity} × {self.title_snapshot}"

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class Payment(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    class Method(models.TextChoices):
        MANUAL = "MANUAL", "Manual"
        CARD = "CARD", "Card"
        APPLE_PAY = "APPLE_PAY", "Apple Pay"
        GOOGLE_PAY = "GOOGLE_PAY", "Google Pay"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank transfer"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default="AED")
    method = models.CharField(max_length=16, choices=Method.choices, default=Method.MANUAL)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    transaction_reference = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    def __str__(self):
        return f"{self.order.reference} payment {self.amount} {self.currency}"


class ReturnRequest(TimeStampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        REFUNDED = "REFUNDED", "Refunded"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="returns")
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name="returns")
    reason = models.TextField(max_length=500)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    refund_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED)

    def __str__(self):
        return f"Return {self.order.reference} {self.get_status_display()}"


class StockMovement(models.Model):
    """Inventory ledger for products; quantity deltas keep a professional audit trail."""

    class Reason(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        SALE = "SALE", "Sale"
        RETURN = "RETURN", "Return"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        RESERVED = "RESERVED", "Reserved"
        RELEASE = "RELEASE", "Release"

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="stock_movements")
    delta = models.IntegerField()
    reason = models.CharField(max_length=10, choices=Reason.choices, default=Reason.ADJUSTMENT)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.listing_id} {self.delta:+d} {self.reason}"


class StockReservation(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RELEASED = "RELEASED", "Released"
        CONVERTED = "CONVERTED", "Converted"
        EXPIRED = "EXPIRED", "Expired"

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="stock_reservations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="reservations")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.listing_id} reserved x{self.quantity}"


class Warehouse(TimeStampedModel):
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=255, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class StockVariation(models.Model):
    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="variations")
    name = models.CharField(max_length=120)
    sku = models.CharField(max_length=120, blank=True)
    attributes = models.JSONField(default=dict, blank=True)
    stock = models.PositiveIntegerField(default=0)
    reserved = models.PositiveIntegerField(default=0)
    sold = models.PositiveIntegerField(default=0)
    price_delta = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="stock")
    min_stock = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]
        unique_together = ("listing", "name")

    def __str__(self):
        return f"{self.listing} - {self.name}"

    @property
    def available(self):
        return max(0, self.stock - self.reserved)
