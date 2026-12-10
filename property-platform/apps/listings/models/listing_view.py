from django.conf import settings
from django.db import models


class ListingView(models.Model):
    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="view_events")
    viewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="listing_view_events")
    session_key = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["listing", "created_at"], name="listing_view_listing_time_idx"),
            models.Index(fields=["session_key", "created_at"], name="listing_view_session_time_idx"),
        ]
