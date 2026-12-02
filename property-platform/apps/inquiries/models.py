from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Inquiry(TimeStampedModel):
    class Channel(models.TextChoices):
        FORM = "FORM", "Website form"
        WHATSAPP = "WHATSAPP", "WhatsApp"
        FACEBOOK = "FACEBOOK", "Facebook"
        INSTAGRAM = "INSTAGRAM", "Instagram"
        TIKTOK = "TIKTOK", "TikTok"
        PHONE = "PHONE", "Phone"
        EMAIL = "EMAIL", "Email"

    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="inquiries")
    client = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=120)
    contact = models.CharField("Phone or email", max_length=120)
    message = models.TextField()
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.FORM)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "inquiries"

    def __str__(self):
        return f"{self.name} → {self.listing}"


class ContactMessage(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        RESOLVED = "RESOLVED", "Resolved"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="contact_messages",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=160)
    message = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} — {self.name}"
