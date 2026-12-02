import re

from django import forms
from django.core.validators import validate_email

from apps.core.mixins import TailwindFormMixin

from .models import Review, SocialLink


class SocialLinkForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = SocialLink
        fields = ("platform", "value", "is_primary")
        labels = {"value": "Number, @handle or link", "is_primary": "Show first"}

    def clean_value(self):
        return self.cleaned_data["value"].strip()

    def clean(self):
        cleaned = super().clean()
        platform, value = cleaned.get("platform"), cleaned.get("value")
        if not platform or not value:
            return cleaned
        P = SocialLink.Platform
        if platform in (P.WHATSAPP, P.PHONE):
            digits = re.sub(r"\D", "", value)
            if len(digits) < 8:
                self.add_error("value", "Enter the full number with country code, e.g. +971 5X XXX XXXX.")
        elif platform == P.EMAIL:
            try:
                validate_email(value)
            except forms.ValidationError:
                self.add_error("value", "Enter a valid email address.")
        elif not value.startswith(("http://", "https://")) and not re.fullmatch(r"@?[\w.\-]{2,60}", value):
            self.add_error("value", "Enter a @handle or the full profile link.")
        return cleaned


class ReviewForm(TailwindFormMixin, forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[(value, f"{value} / 5") for value in range(5, 0, -1)],
        coerce=int,
        label="Rating",
    )

    class Meta:
        model = Review
        fields = ("category", "rating", "body")
        widgets = {
            "body": forms.Textarea(attrs={"rows": 4, "maxlength": 1200}),
        }
