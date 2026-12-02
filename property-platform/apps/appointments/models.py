from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Appointment(TimeStampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        DECLINED = "DECLINED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    OPEN_STATUSES = (Status.REQUESTED, Status.CONFIRMED)

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="appointments")
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appointments")
    scheduled_for = models.DateTimeField("Preferred date & time")
    note = models.TextField("Note to the owner", blank=True, max_length=500)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED)
    owner_note = models.TextField(blank=True, max_length=500)

    class Meta:
        ordering = ["scheduled_for"]
        indexes = [models.Index(fields=["listing", "status", "scheduled_for"])]

    def __str__(self):
        return f"{self.listing} @ {self.scheduled_for:%Y-%m-%d %H:%M}"

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES
