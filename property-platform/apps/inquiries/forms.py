from django import forms

from apps.core.mixins import TailwindFormMixin

from .models import ContactMessage, Inquiry


class InquiryForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ("name", "contact", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 4})}


class ContactMessageForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")
        widgets = {
            "message": forms.Textarea(attrs={"rows": 6}),
        }
