"""Saved searches + matching alerts + recently viewed for `apps.listings`."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class SavedSearch(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_searches")
    name = models.CharField(max_length=120)
    querystring = models.CharField(max_length=500, blank=True, help_text="Raw querystring, e.g. ?city=Dubai&category=CAR")
    filters = models.JSONField(default=dict, blank=True, help_text="Parsed filter params for matching.")
    notify = models.BooleanField(default=True, help_text="Send a notification when new matching listings appear.")
    last_matched_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=("user", "name"), name="unique_saved_search_per_user")]

    def __str__(self):
        return f"{self.user} — {self.name}"
