from django import forms
from django.conf import settings

from apps.accounts.models import User
from apps.core.countries import country_choices
from apps.core.mixins import TailwindFormMixin

from .models import Listing


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": "image/*"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(item, initial) for item in data if item]
        return [single_clean(data, initial)] if data else []


class ListingForm(TailwindFormMixin, forms.ModelForm):
    """Owner form to create/edit a listing. Category-specific fields are stored in `attributes`."""

    ATTRIBUTE_FIELDS = (
        "bedrooms",
        "bathrooms",
        "area_m2",
        "year",
        "mileage",
        "brand",
        "part_number",
        "compatible_with",
        "condition",
        "furnished",
        "parking",
        "transmission",
        "fuel_type",
        "land_use",
        "stock",
        "warranty",
    )

    bedrooms = forms.IntegerField(required=False, min_value=0, max_value=100)
    bathrooms = forms.IntegerField(required=False, min_value=0, max_value=100)
    area_m2 = forms.IntegerField(required=False, min_value=0, label="Area (m²)")
    year = forms.IntegerField(required=False, min_value=1900, max_value=2100)
    mileage = forms.IntegerField(required=False, min_value=0, label="Mileage (km)")
    brand = forms.CharField(required=False, max_length=60, label="Brand / model")
    # Car spare parts
    part_number = forms.CharField(required=False, max_length=80, label="Part number / SKU")
    compatible_with = forms.CharField(required=False, max_length=200, label="Compatible vehicles")
    condition = forms.ChoiceField(
        required=False,
        choices=[("", "Condition (n/a)"), ("NEW", "New"), ("USED", "Used"), ("REFURBISHED", "Refurbished")],
        label="Condition",
    )
    # Additional category-specific attributes (stored in `attributes`)
    furnished = forms.ChoiceField(required=False, choices=[("", "Furnished?"), ("YES", "Furnished"), ("NO", "Unfurnished")], label="Furnished")
    parking = forms.IntegerField(required=False, min_value=0, label="Parking spaces")
    transmission = forms.ChoiceField(
        required=False, choices=[("", "Transmission"), ("AUTOMATIC", "Automatic"), ("MANUAL", "Manual")], label="Transmission"
    )
    fuel_type = forms.ChoiceField(
        required=False,
        choices=[("", "Fuel type"), ("PETROL", "Petrol"), ("DIESEL", "Diesel"), ("ELECTRIC", "Electric"), ("HYBRID", "Hybrid")],
        label="Fuel type",
    )
    land_use = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Land use"),
            ("RESIDENTIAL", "Residential"),
            ("COMMERCIAL", "Commercial"),
            ("AGRICULTURAL", "Agricultural"),
            ("INDUSTRIAL", "Industrial"),
        ],
        label="Land use",
    )
    stock = forms.IntegerField(required=False, min_value=0, label="Stock quantity")
    warranty = forms.CharField(required=False, max_length=120, label="Warranty")
    images = MultipleImageField(required=False, label="Photos")
    country = forms.ChoiceField(choices=country_choices(), initial="AE", label="Country")
    latitude = forms.FloatField(
        required=False,
        min_value=-90,
        max_value=90,
        widget=forms.HiddenInput(attrs={"data-map-latitude": ""}),
    )
    longitude = forms.FloatField(
        required=False,
        min_value=-180,
        max_value=180,
        widget=forms.HiddenInput(attrs={"data-map-longitude": ""}),
    )
    exact_location_public = forms.BooleanField(
        required=False,
        label="Show exact location and address publicly",
    )
    owner = forms.ModelChoiceField(
        queryset=User.objects.filter(role=User.Role.OWNER, is_superuser=False),
        required=False,
        label="Property owner",
    )

    class Meta:
        model = Listing
        fields = (
            "title",
            "description",
            "category",
            "listing_type",
            "price",
            "currency",
            "rent_period",
            "latitude",
            "longitude",
            "exact_location_public",
            "address",
            "city",
            "region",
            "country",
            "owner",
        )
        widgets = {"description": forms.Textarea(attrs={"rows": 6})}

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if not user or not user.is_platform_admin:
            self.fields.pop("owner")
        else:
            self.fields["owner"].required = True
        if self.instance and self.instance.pk:
            for key in self.ATTRIBUTE_FIELDS:
                self.fields[key].initial = (self.instance.attributes or {}).get(key)

    def clean_images(self):
        files = self.cleaned_data.get("images") or []
        existing = self.instance.images.count() if self.instance.pk else 0
        if existing + len(files) > settings.LISTING_MAX_IMAGES:
            raise forms.ValidationError(f"A listing can have at most {settings.LISTING_MAX_IMAGES} photos.")
        limit = settings.LISTING_MAX_IMAGE_MB * 1024 * 1024
        for f in files:
            if f.size > limit:
                raise forms.ValidationError(f"{f.name} is larger than {settings.LISTING_MAX_IMAGE_MB} MB.")
        return files

    def clean(self):
        cleaned = super().clean()
        if (cleaned.get("latitude") is None) != (cleaned.get("longitude") is None):
            message = "Choose a map pin, or clear both coordinates."
            self.add_error("latitude", message)
            self.add_error("longitude", message)
        if cleaned.get("listing_type") != Listing.Type.RENT:
            cleaned["rent_period"] = ""
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        attrs = dict(instance.attributes or {})
        for key in self.ATTRIBUTE_FIELDS:
            value = self.cleaned_data.get(key)
            if value in (None, ""):
                attrs.pop(key, None)
            else:
                attrs[key] = value
        instance.attributes = attrs
        if commit:
            instance.save()
            self.save_images(instance)
        return instance

    def save_images(self, listing):
        start = listing.images.count()
        for offset, f in enumerate(self.cleaned_data.get("images") or []):
            listing.images.create(image=f, position=start + offset)


class SearchFilterForm(TailwindFormMixin, forms.Form):
    """Renders the public filter bar (the search itself reads request.GET directly)."""

    q = forms.CharField(
        label="Keyword or location",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Keyword, neighborhood or address"}),
    )
    category = forms.ChoiceField(required=False, choices=[("", "All categories"), *Listing.Category.choices])
    type = forms.ChoiceField(label="Buy or rent", required=False, choices=[("", "Buy or rent"), *Listing.Type.choices])
    city = forms.CharField(label="City or region", required=False, widget=forms.TextInput(attrs={"placeholder": "City or region"}))
    country = forms.ChoiceField(
        label="Country",
        required=False,
        choices=[("", "All countries"), *country_choices()],
    )
    min_price = forms.DecimalField(required=False, min_value=0, widget=forms.NumberInput(attrs={"placeholder": "Min price"}))
    max_price = forms.DecimalField(required=False, min_value=0, widget=forms.NumberInput(attrs={"placeholder": "Max price"}))
    min_bedrooms = forms.ChoiceField(required=False, choices=[("", "Bedrooms"), *[(str(i), f"{i}+") for i in range(1, 7)]])
    # expanded category-specific filters
    condition = forms.ChoiceField(required=False, choices=[("", "Any condition"), ("NEW", "New"), ("USED", "Used"), ("REFURBISHED", "Refurbished")])
    furnished = forms.ChoiceField(required=False, choices=[("", "Any furnishing"), ("YES", "Furnished"), ("NO", "Unfurnished")])
    transmission = forms.ChoiceField(required=False, choices=[("", "Any transmission"), ("AUTOMATIC", "Automatic"), ("MANUAL", "Manual")])
    fuel_type = forms.ChoiceField(
        required=False, choices=[("", "Any fuel"), ("PETROL", "Petrol"), ("DIESEL", "Diesel"), ("ELECTRIC", "Electric"), ("HYBRID", "Hybrid")]
    )
    mileage_min = forms.IntegerField(required=False, min_value=0, widget=forms.NumberInput(attrs={"placeholder": "Min mileage"}))
    mileage_max = forms.IntegerField(required=False, min_value=0, widget=forms.NumberInput(attrs={"placeholder": "Max mileage"}))
    year_min = forms.IntegerField(required=False, min_value=1900, widget=forms.NumberInput(attrs={"placeholder": "Min year"}))
    year_max = forms.IntegerField(required=False, min_value=1900, widget=forms.NumberInput(attrs={"placeholder": "Max year"}))
    part_number = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "Part number / OEM"}))
    land_use = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Any land use"),
            ("RESIDENTIAL", "Residential"),
            ("COMMERCIAL", "Commercial"),
            ("AGRICULTURAL", "Agricultural"),
            ("INDUSTRIAL", "Industrial"),
        ],
    )
    sort = forms.ChoiceField(
        required=False,
        choices=[("", "Newest"), ("price_asc", "Price †‘"), ("price_desc", "Price †“")],
    )
