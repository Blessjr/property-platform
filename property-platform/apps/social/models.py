from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel

from . import services


class SocialLink(models.Model):
    """One of an owner's contact channels; shown as buttons on each of their listings."""

    class Platform(models.TextChoices):
        WHATSAPP = "WHATSAPP", "WhatsApp"
        FACEBOOK = "FACEBOOK", "Facebook"
        INSTAGRAM = "INSTAGRAM", "Instagram"
        TIKTOK = "TIKTOK", "TikTok"
        TELEGRAM = "TELEGRAM", "Telegram"
        X = "X", "X (Twitter)"
        YOUTUBE = "YOUTUBE", "YouTube"
        LINKEDIN = "LINKEDIN", "LinkedIn"
        PHONE = "PHONE", "Phone call"
        EMAIL = "EMAIL", "Email"

    owner = models.ForeignKey("accounts.OwnerProfile", on_delete=models.CASCADE, related_name="social_links")
    platform = models.CharField(max_length=10, choices=Platform.choices)
    value = models.CharField(max_length=255, help_text="Number (WhatsApp/phone), @handle, or full URL")
    is_primary = models.BooleanField(default=False)

    class Meta:
        unique_together = ("owner", "platform")
        ordering = ["-is_primary", "platform"]

    def __str__(self):
        return f"{self.owner} – {self.platform}"

    @property
    def button_classes(self):
        return services.BUTTON_STYLES.get(self.platform, "bg-slate-600 hover:bg-slate-700")

    def contact_url(self, listing=None, request=None):
        title, url = "", ""
        if listing is not None:
            title = listing.title
            url = request.build_absolute_uri(listing.get_absolute_url()) if request else listing.get_absolute_url()
        return services.build_contact_url(self.platform, self.value, title, url)


class Review(TimeStampedModel):
    class Category(models.TextChoices):
        WEBSITE = "WEBSITE", "Website"
        SERVICES = "SERVICES", "Services"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Awaiting review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    category = models.CharField(max_length=8, choices=Category.choices)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    body = models.CharField(max_length=1200)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=("user", "category"), name="unique_review_per_category_per_user")
        ]

    def __str__(self):
        return f"{self.get_category_display()} review by {self.user}"
