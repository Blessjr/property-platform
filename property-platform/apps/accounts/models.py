from typing import Any

from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.models import TimeStampedModel


class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = "CLIENT", "Client"
        OWNER = "OWNER", "Owner"
        WEBSITE_ADMIN = "WEBSITE_ADMIN", "Website Admin"
        SUPERADMIN = "SUPERADMIN", "Superadmin"

    role = models.CharField(max_length=13, choices=Role.choices, default=Role.CLIENT)
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="profiles/", blank=True)
    # Account preferences + multi-role
    preferred_language = models.CharField(max_length=5, blank=True, default="en")
    preferred_currency = models.CharField(max_length=3, blank=True, default="AED")
    privacy_preferences = models.JSONField(default=dict, blank=True)
    extra_roles = models.JSONField(default=list, blank=True, help_text="Additional roles when multi-role enabled.")

    def has_role(self, role_name):
        if self.role == role_name:
            return True
        return role_name in (self.extra_roles or [])

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_superuser:
            self.role = self.Role.SUPERADMIN
            self.is_staff = True
        elif self.role == self.Role.SUPERADMIN:
            self.role = self.Role.CLIENT
            self.is_staff = False
        elif self.role == self.Role.WEBSITE_ADMIN:
            self.is_staff = True
        else:
            self.is_staff = False
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"role", "is_staff"}
        super().save(*args, **kwargs)

    @property
    def is_owner(self):
        return self.role == self.Role.OWNER

    @property
    def is_website_admin(self):
        return self.role == self.Role.WEBSITE_ADMIN and not self.is_superuser

    @property
    def is_superadmin(self):
        return self.is_superuser

    @property
    def is_platform_admin(self):
        return self.is_website_admin or self.is_superuser

    @property
    def is_platform_owner(self):
        return self.is_superuser

    @property
    def can_publish(self):
        return self.is_owner or self.is_website_admin or self.is_superuser


class OwnerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="owner_profile")
    display_name = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    logo = models.ImageField(upload_to="owners/", blank=True)
    verified = models.BooleanField(default=False)
    # Business-account fields (multi-seller / owner-agent). All optional.
    business_name = models.CharField(max_length=200, blank=True)
    business_registration = models.CharField(max_length=120, blank=True, verbose_name="Business registration number")
    trade_license = models.CharField(max_length=120, blank=True, verbose_name="Trade license number")
    office_address = models.CharField(max_length=255, blank=True)
    website = models.URLField(blank=True)
    social_media = models.CharField(max_length=255, blank=True, verbose_name="Social media links")
    operating_hours = models.CharField(max_length=200, blank=True)
    available_marketplace_categories = models.JSONField(default=list, blank=True)
    verification_status = models.CharField(
        max_length=15,
        blank=True,
        default="NOT_SUBMITTED",
        choices=[
            ("NOT_SUBMITTED", "Not submitted"),
            ("PENDING", "Pending"),
            ("UNDER_REVIEW", "Under review"),
            ("VERIFIED", "Verified"),
            ("REJECTED", "Rejected"),
            ("EXPIRED", "Expired"),
        ],
    )

    def __str__(self):
        return self.display_name


class VerificationRequest(models.Model):
    """Verification center: individual / business / ownership / document checks."""

    class Scope(models.TextChoices):
        IDENTITY = "IDENTITY", "Individual identity"
        BUSINESS = "BUSINESS", "Business registration"
        LAND_OWNERSHIP = "LAND_OWNERSHIP", "Land ownership"
        PROPERTY_OWNERSHIP = "PROPERTY_OWNERSHIP", "Property ownership"
        VEHICLE = "VEHICLE", "Vehicle documentation"
        SPARE_PARTS = "SPARE_PARTS", "Spare-parts seller"
        AGENT = "AGENT", "Real estate agent"

    class Status(models.TextChoices):
        NOT_SUBMITTED = "NOT_SUBMITTED", "Not submitted"
        PENDING = "PENDING", "Pending"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"
        EXPIRED = "EXPIRED", "Expired"

    class DocType(models.TextChoices):
        EMIRATES_ID = "EMIRATES_ID", "Emirates ID"
        PASSPORT = "PASSPORT", "Passport"
        TRADE_LICENSE = "TRADE_LICENSE", "Trade license"
        DEED = "DEED", "Title deed"
        REGISTRATION = "REGISTRATION", "Registration"
        INSPECTION = "INSPECTION", "Inspection report"
        AUTHORIZATION = "AUTHORIZATION", "Authorization letter"
        OTHER = "OTHER", "Other"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verification_requests")
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.IDENTITY)
    doc_type = models.CharField(max_length=20, choices=DocType.choices, default=DocType.OTHER)
    document = models.FileField(upload_to="verification/", blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    note = models.TextField(blank=True, max_length=500)
    rejection_reason = models.CharField(max_length=500, blank=True)
    admin_note = models.TextField(blank=True, max_length=500)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.user} — {self.get_scope_display()} ({self.get_status_display()})"


class SavedAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_addresses")
    label = models.CharField(max_length=120, blank=True, default="Home")
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100, blank=True, default="Dubai")
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=2, blank=True, default="AE")
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label}: {self.address}"


class TwoFactorSecret(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="two_factor")
    secret = models.CharField(max_length=64)
    enabled = models.BooleanField(default=False)
    confirmed = models.BooleanField(default=False)
    backup_codes = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"2FA {self.user}"
