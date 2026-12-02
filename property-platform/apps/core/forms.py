from django import forms

from apps.core.mixins import TailwindFormMixin
from apps.core.models import SiteSettings


class SiteSettingsForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = (
            "site_name",
            "logo",
            "contact_email",
            "contact_phone",
            "contact_address",
            "whatsapp_url",
            "facebook_url",
            "tiktok_url",
            "instagram_url",
            "linkedin_url",
        )
        labels = {
            "site_name": "Website name",
            "logo": "Website logo",
            "contact_email": "Public contact email",
            "contact_phone": "Public contact phone",
            "contact_address": "Office address",
            "whatsapp_url": "WhatsApp contact link",
            "facebook_url": "Facebook page",
            "tiktok_url": "TikTok page",
            "instagram_url": "Instagram page",
            "linkedin_url": "LinkedIn page",
        }
        widgets = {"contact_address": forms.TextInput(attrs={"autocomplete": "street-address"})}

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and logo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("The website logo must be 5 MB or smaller.")
        return logo
