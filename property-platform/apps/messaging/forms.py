from django import forms

from apps.core.mixins import TailwindFormMixin


class MessageForm(TailwindFormMixin, forms.Form):
    body = forms.CharField(
        label="Message", max_length=2000, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Write your message…"})
    )
