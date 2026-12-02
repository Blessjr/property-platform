from django import forms

from apps.core.mixins import TailwindFormMixin
from apps.listings.models import Listing

from .models import FinancialRecord


class FinancialRecordForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = FinancialRecord
        fields = ("listing", "completed_on", "amount", "commission", "expenses", "note")
        widgets = {
            "completed_on": forms.DateInput(attrs={"type": "date"}),
            "note": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "amount": "Record the completed deal amount, not the listing's asking price.",
            "commission": "Enter the commission actually agreed or received; use zero if none.",
            "expenses": "Enter expenses associated with this recorded deal.",
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["listing"].queryset = Listing.objects.filter(owner=user).order_by("title")

    def save(self, commit=True):
        record = super().save(commit=False)
        record.owner = record.listing.owner
        record.listing_title = record.listing.title
        record.transaction_type = record.listing.listing_type
        record.currency = record.listing.currency
        record.recorded_by = self.user
        if commit:
            record.save()
            self.save_m2m()
        return record
