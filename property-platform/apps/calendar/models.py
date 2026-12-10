"""Calendar app: events, recurring events, staff, service, assigned staff, scheduling."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Staff(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=120, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "staff"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Service(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, max_length=500)
    duration_minutes = models.PositiveIntegerField(default=30)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="AED")

    def __str__(self):
        return self.name


class CalendarEvent(TimeStampedModel):
    class Recurrence(models.TextChoices):
        NONE = "NONE", "No recurrence"
        DAILY = "DAILY", "Daily"
        WEEKLY = "WEEKLY", "Weekly"
        BIWEEKLY = "BIWEEKLY", "Every 2 weeks"
        MONTHLY = "MONTHLY", "Monthly"

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=1000)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)
    all_day = models.BooleanField(default=False)
    location = models.CharField(max_length=255, blank=True)
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, related_name="events")
    assigned_staff = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, blank=True, related_name="events")
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    recurrence = models.CharField(max_length=8, choices=Recurrence.choices, default=Recurrence.NONE)
    recurrence_until = models.DateField(null=True, blank=True)
    color = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["starts_at"]
        indexes = [models.Index(fields=["starts_at"]), models.Index(fields=["assigned_staff", "starts_at"])]

    def __str__(self):
        return f"{self.title} @ {self.starts_at:%Y-%m-%d %H:%M}"


class GoogleCalendarConnection(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="google_calendar")
    calendar_id = models.CharField(max_length=255, default="primary", blank=True)
    access_token = models.TextField(blank=True, editable=False)  # never rendered
    refresh_token = models.TextField(blank=True, editable=False)
    token_expiry = models.DateTimeField(null=True, blank=True)
    sync_enabled = models.BooleanField(default=False)

    def __str__(self):
        return f"Google Calendar ({self.user})"

    def has_credentials(self):
        return bool(self.refresh_token or self.access_token)


class GoogleEventLink(TimeStampedModel):
    event = models.OneToOneField(CalendarEvent, on_delete=models.CASCADE, related_name="google_link")
    remote_event_id = models.CharField(max_length=255, blank=True)
    calendar_id = models.CharField(max_length=255, default="primary", blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, max_length=500)
