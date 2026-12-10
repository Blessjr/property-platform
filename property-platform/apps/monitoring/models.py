"""System health + error + security + backup monitoring."""

from __future__ import annotations

from django.db import models

from apps.core.models import TimeStampedModel


class ErrorLog(TimeStampedModel):
    class Level(models.TextChoices):
        ERROR = "ERROR", "Error"
        WARNING = "WARNING", "Warning"
        INFO = "INFO", "Info"

    level = models.CharField(max_length=8, choices=Level.choices, default=Level.ERROR)
    message = models.TextField()
    source = models.CharField(max_length=200, blank=True)
    path = models.CharField(max_length=500, blank=True)
    traceback = models.TextField(blank=True)
    count = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-created_at"]


class FailedLogin(TimeStampedModel):
    username = models.CharField(max_length=150, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["ip_address", "-created_at"])]


class Backup(TimeStampedModel):
    class Status(models.TextChoices):
        OK = "OK", "OK"
        FAILED = "FAILED", "Failed"

    name = models.CharField(max_length=200)
    path = models.CharField(max_length=500)
    size_bytes = models.PositiveIntegerField(default=0)
    kind = models.CharField(max_length=30, default="sqlite")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OK)
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
