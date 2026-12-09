from django import forms

from apps.core.mixins import TailwindFormMixin


class ApplicationForm(TailwindFormMixin, forms.Form):
    message = forms.CharField(
        label="Tell the owner about yourself and your request",
        max_length=1500,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Do not share ID numbers, bank details or passwords here.",
    )
    amount = forms.DecimalField(required=False, min_value=0, max_digits=14, decimal_places=2)
    move_in_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    occupants = forms.IntegerField(required=False, min_value=1, max_value=50, label="Number of occupants")

    def __init__(self, *args, listing=None, **kwargs):
        super().__init__(*args, **kwargs)
        if listing is not None and listing.listing_type == "RENT":
            self.fields["amount"].label = f"Your budget per {listing.rent_period or 'period'} ({listing.currency})"
        else:
            self.fields["amount"].label = f"Your offer ({listing.currency if listing else ''})".strip()
            del self.fields["move_in_date"]
            del self.fields["occupants"]
