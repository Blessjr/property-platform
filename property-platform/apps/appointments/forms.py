from django import forms

from apps.core.mixins import TailwindFormMixin


class VisitRequestForm(TailwindFormMixin, forms.Form):
    scheduled_for = forms.DateTimeField(
        label="Preferred date & time",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
    )
    note = forms.CharField(label="Note (optional)", required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 2}))
