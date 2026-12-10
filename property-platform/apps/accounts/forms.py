from collections import OrderedDict

import phonenumbers
from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.core.exceptions import ValidationError
from phonenumbers import NumberParseException, PhoneNumberFormat, region_code_for_number

from apps.core.countries import phone_country_choices
from apps.core.mixins import TailwindFormMixin

from .models import OwnerProfile, User


def phone_region_field():
    return forms.ChoiceField(
        choices=[("", "Select country"), *phone_country_choices()],
        required=False,
        initial="AE",
        label="Country / calling code",
        widget=forms.Select(attrs={"data-phone-region": "", "autocomplete": "country"}),
    )


class LoginForm(TailwindFormMixin, AuthenticationForm):
    remember = forms.BooleanField(required=False, label="Keep me signed in for 30 days")


class StyledPasswordChangeForm(TailwindFormMixin, PasswordChangeForm):
    pass


class InternationalPhoneFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        phone_region = self.fields.pop("phone_region")
        ordered_fields = list(self.fields.items())
        phone_index = next((index for index, (name, _) in enumerate(ordered_fields) if name == "phone"), len(ordered_fields))
        ordered_fields.insert(phone_index, ("phone_region", phone_region))
        self.fields = OrderedDict(ordered_fields)

        self.fields["phone"].widget.input_type = "tel"
        self.fields["phone"].widget.attrs.update({"autocomplete": "tel-national", "inputmode": "tel"})
        self.fields["phone"].help_text = "Choose a country and enter its national number, or include the + country code."
        existing_phone = self.initial.get("phone", "")
        if not self.is_bound and existing_phone:
            try:
                region = region_code_for_number(phonenumbers.parse(existing_phone, None))
            except NumberParseException:
                region = None
            if region in dict(phone_country_choices()):
                self.fields["phone_region"].initial = region
        elif not self.is_bound:
            self.fields["phone_region"].widget.attrs["data-phone-country-autodetect"] = "true"

    def clean_phone(self):
        value = (self.cleaned_data.get("phone") or "").strip()
        if not value:
            return ""
        region = self.cleaned_data.get("phone_region") or None
        try:
            number = phonenumbers.parse(value, region)
        except NumberParseException as exc:
            raise ValidationError("Enter a valid phone number for the selected country.") from exc
        if not phonenumbers.is_valid_number(number):
            raise ValidationError("Enter a valid phone number for the selected country.")
        return phonenumbers.format_number(number, PhoneNumberFormat.E164)


class RegisterForm(InternationalPhoneFormMixin, TailwindFormMixin, UserCreationForm):
    """Public sign-up creates client accounts only."""

    email = forms.EmailField(required=True)
    phone_region = phone_region_field()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "phone")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CLIENT
        if commit:
            user.save()
            self.save_m2m()
        return user


class OwnerAccountCreateForm(InternationalPhoneFormMixin, TailwindFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    phone_region = phone_region_field()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "phone")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.OWNER
        if commit:
            user.save()
            self.save_m2m()
        return user


class ProfileForm(InternationalPhoneFormMixin, TailwindFormMixin, forms.ModelForm):
    """Personal information. Role and username cannot be changed here."""

    email = forms.EmailField(required=True)
    phone_region = phone_region_field()

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "phone",
            "avatar",
            "preferred_language",
            "preferred_currency",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.conf import settings

        from apps.core.mixins import INPUT_CLASSES
        from apps.currency.services import supported_currency_choices

        instance = kwargs.get("instance")
        language_choices = list(getattr(settings, "LANGUAGES", [("en", "English"), ("fr", "French"), ("ar", "Arabic")]))
        current_language = getattr(instance, "preferred_language", "en") if instance else "en"
        current_currency = getattr(instance, "preferred_currency", "AED") if instance else "AED"

        self.fields["preferred_language"] = forms.ChoiceField(
            choices=language_choices,
            required=False,
            initial=current_language or "en",
            label="Preferred language",
        )
        self.fields["preferred_language"].widget.attrs["class"] = INPUT_CLASSES
        self.fields["preferred_currency"] = forms.ChoiceField(
            choices=supported_currency_choices(),
            required=False,
            initial=current_currency or "AED",
            label="Preferred currency",
        )
        self.fields["preferred_currency"].widget.attrs["class"] = INPUT_CLASSES

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar and avatar.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Profile images must be 5 MB or smaller.")
        return avatar

    def clean_preferred_language(self):
        return self.cleaned_data.get("preferred_language") or "en"

    def clean_preferred_currency(self):
        return (self.cleaned_data.get("preferred_currency") or "AED").upper()


class OwnerProfileForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = OwnerProfile
        fields = (
            "display_name",
            "bio",
            "logo",
            "business_name",
            "business_registration",
            "trade_license",
            "office_address",
            "website",
            "social_media",
            "operating_hours",
            "available_marketplace_categories",
        )
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}
        labels = {"display_name": "Public name (shown to clients)", "logo": "Logo / photo"}


class SellerRegisterForm(InternationalPhoneFormMixin, TailwindFormMixin, UserCreationForm):
    """Public seller registration '” only enabled when `SINGLE_OWNER_MODE` is off."""

    email = forms.EmailField(required=True)
    phone_region = phone_region_field()
    business_name = forms.CharField(required=False, max_length=200, label="Business name")
    business_registration = forms.CharField(required=False, max_length=120, label="Business registration number")
    trade_license = forms.CharField(required=False, max_length=120, label="Trade license number")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "phone")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.OWNER
        if commit:
            user.save()
            self.save_m2m()
            profile, _ = OwnerProfile.objects.get_or_create(user=user, defaults={"display_name": user.get_username()})
            profile.business_name = self.cleaned_data.get("business_name", "")
            profile.business_registration = self.cleaned_data.get("business_registration", "")
            profile.trade_license = self.cleaned_data.get("trade_license", "")
            if self.cleaned_data.get("business_name"):
                profile.display_name = self.cleaned_data["business_name"][:120]
            if profile.business_registration or profile.trade_license or profile.business_name:
                profile.verification_status = "PENDING"
            profile.save()
        return user
