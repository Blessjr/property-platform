from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class FinancialRecord(TimeStampedModel):
    class TransactionType(models.TextChoices):
        SALE = "SALE", "Sale"
        RENT = "RENT", "Rental"

    listing = models.ForeignKey(
        "listings.Listing",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="financial_records",
    )
    listing_title = models.CharField(max_length=200)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="financial_records",
    )
    transaction_type = models.CharField(max_length=4, choices=TransactionType.choices)
    completed_on = models.DateField(default=timezone.localdate)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    commission = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    expenses = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default="AED")
    note = models.CharField(max_length=500, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="recorded_financial_records",
    )

    class Meta:
        ordering = ["-completed_on", "-created_at"]
        indexes = [models.Index(fields=["owner", "completed_on"])]

    def __str__(self):
        return f"{self.get_transaction_type_display()}: {self.listing_title} ({self.currency} {self.amount})"

    @property
    def net_commission(self):
        return self.commission - self.expenses

    def save(self, *args, **kwargs):
        if self.listing_id:
            if not self.listing_title:
                self.listing_title = self.listing.title
            if not self.transaction_type:
                self.transaction_type = self.listing.listing_type
            if not self.currency:
                self.currency = self.listing.currency
        super().save(*args, **kwargs)
