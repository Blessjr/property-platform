from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel


class Application(TimeStampedModel):
    """A light rental application / purchase offer. Deliberately no ID or bank documents (privacy)."""

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        REVIEW = "UNDER_REVIEW", "Under review"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    ACTIVE_STATUSES = (Status.SUBMITTED, Status.REVIEW, Status.ACCEPTED)

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    message = models.TextField(max_length=1500)
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    move_in_date = models.DateField(null=True, blank=True)
    occupants = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    owner_note = models.TextField(blank=True, max_length=500)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.applicant} → {self.listing}"

    @property
    def kind_label(self):
        return "Rental application" if self.listing.listing_type == "RENT" else "Purchase offer"

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES
