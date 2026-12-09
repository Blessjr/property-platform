from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from apps.core.countries import country_name
from apps.core.models import TimeStampedModel


class ListingQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Listing.Status.PUBLISHED)


class Listing(TimeStampedModel):
    class Category(models.TextChoices):
        HOUSE = "HOUSE", "House"
        VILLA = "VILLA", "Villa"
        DUPLEX = "DUPLEX", "Duplex"
        TOWNHOUSE = "TOWNHOUSE", "Townhouse"
        PENTHOUSE = "PENTHOUSE", "Penthouse"
        APARTMENT = "APARTMENT", "Apartment"
        OFFICE = "OFFICE", "Office"
        SHOP = "SHOP", "Shop"
        COMMERCIAL = "COMMERCIAL", "Commercial building"
        LAND = "LAND", "Land / plot"
        CAR = "CAR", "Car"
        SUV = "SUV", "SUV / 4x4"
        TRUCK = "TRUCK", "Truck"
        VAN = "VAN", "Van"
        MOTORCYCLE = "MOTORCYCLE", "Motorcycle"
        CAR_SPARE_PARTS = "CAR_SPARE_PARTS", "Car spare parts"
        OTHER = "OTHER", "Other"

    class Type(models.TextChoices):
        SALE = "SALE", "For sale"
        RENT = "RENT", "For rent"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        UNVERIFIED = "UNVERIFIED", "Unverified"
        PENDING = "PENDING_REVIEW", "Pending review"
        PUBLISHED = "PUBLISHED", "Published / available"
        VERIFIED = "VERIFIED", "Verified"
        RESERVED = "RESERVED", "Reserved"
        UNDER_NEGOTIATION = "UNDER_NEGOTIATION", "Under negotiation"
        OUT_OF_STOCK = "OUT_OF_STOCK", "Out of stock"
        SOLD = "SOLD", "Sold"
        RENTED = "RENTED", "Rented"
        CLOSED = "CLOSED", "Sold / rented"
        EXPIRED = "EXPIRED", "Expired"
        SUSPENDED = "SUSPENDED", "Suspended"
        REJECTED = "REJECTED", "Rejected"
        ARCHIVED = "ARCHIVED", "Archived"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=16, choices=Category.choices)
    listing_type = models.CharField("Offer", max_length=4, choices=Type.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    price = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default="AED")
    rent_period = models.CharField(max_length=10, blank=True, help_text="Rent only, e.g. month, week, day")

    latitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    exact_location_public = models.BooleanField(
        "Show exact location and address publicly",
        default=False,
        help_text="When disabled, public maps use an approximate location and hide the full address.",
    )

    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, db_index=True)
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=2, default="AE")

    # Category-specific details: bedrooms, bathrooms, area_m2, year, mileage, brand...
    attributes = models.JSONField(default=dict, blank=True)

    featured = models.BooleanField(default=False)
    views = models.PositiveIntegerField(default=0)

    objects = ListingQuerySet.as_manager()

    class Meta:
        ordering = ["-featured", "-created_at"]
        indexes = [
            models.Index(fields=["status", "category", "listing_type"]),
            models.Index(fields=["latitude", "longitude"], name="listings_li_latitud_6dd1bf_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("listings:detail", args=[self.pk])

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    @property
    def country_name(self):
        return country_name(self.country)

    @property
    def cover(self):
        images = list(self.images.all())  # uses prefetch cache when available
        return images[0] if images else None
