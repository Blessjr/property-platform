from django.db import models


class ListingImage(models.Model):
    listing = models.ForeignKey("listings.Listing", on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="listings/%Y/%m/")
    position = models.PositiveSmallIntegerField(default=0)
    alt_text = models.CharField(
        max_length=255,
        blank=True,
        help_text="Describe the photo for screen readers and SEO. Defaults to the listing title.",
    )

    class Meta:
        ordering = ["position", "id"]

    @property
    def display_alt(self):
        return self.alt_text.strip() or self.listing.title
