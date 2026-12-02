from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Conversation(TimeStampedModel):
    """One thread per (listing, client). The other participant is always the listing's owner."""

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="conversations")
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations_as_client")

    class Meta:
        unique_together = ("listing", "client")
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.client} ↔ {self.listing}"

    @property
    def owner(self):
        return self.listing.owner

    def is_participant(self, user):
        return user.pk in (self.client_id, self.listing.owner_id)

    def other_party(self, user):
        return self.owner if user.pk == self.client_id else self.client

    def display_name_for(self, user):
        """Name of the person on the other side, as `user` should see it."""
        other = self.other_party(user)
        profile = getattr(other, "owner_profile", None)
        if other.pk == self.listing.owner_id and profile:
            return profile.display_name
        return other.get_full_name() or other.get_username()


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["conversation", "read_at"])]

    def __str__(self):
        return self.body[:40]
