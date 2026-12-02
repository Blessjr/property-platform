import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("listings", "0003_remove_listing_listings_li_latitud_6dd1bf_idx_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="listing",
            name="latitude",
            field=models.FloatField(
                blank=True,
                null=True,
                validators=[
                    django.core.validators.MinValueValidator(-90),
                    django.core.validators.MaxValueValidator(90),
                ],
            ),
        ),
        migrations.AddField(
            model_name="listing",
            name="longitude",
            field=models.FloatField(
                blank=True,
                null=True,
                validators=[
                    django.core.validators.MinValueValidator(-180),
                    django.core.validators.MaxValueValidator(180),
                ],
            ),
        ),
        migrations.AddField(
            model_name="listing",
            name="exact_location_public",
            field=models.BooleanField(
                default=False,
                help_text="When disabled, public maps use an approximate location and hide the full address.",
                verbose_name="Show exact location and address publicly",
            ),
        ),
        migrations.AddIndex(
            model_name="listing",
            index=models.Index(
                fields=["latitude", "longitude"],
                name="listings_li_latitud_6dd1bf_idx",
            ),
        ),
    ]
