"""Multi-currency support with explicit, admin-managed exchange rates + original-currency clarity.

Original listing currency is always preserved. Conversions are *display estimates*; a real FX
feed can refresh `ExchangeRate`. Totals are never converted implicitly; see `convert()`.
"""

from __future__ import annotations

from django.db import models

SUPPORTED_CURRENCIES = [
    ("AED", "United Arab Emirates Dirham"),
    ("USD", "US Dollar"),
    ("EUR", "Euro"),
    ("GBP", "British Pound"),
    ("XAF", "CFA Franc BEAC"),
    ("XOF", "CFA Franc BCEAO"),
    ("SAR", "Saudi Riyal"),
    ("QAR", "Qatari Riyal"),
    ("KWD", "Kuwaiti Dinar"),
    ("CHF", "Swiss Franc"),
]

CURRENCY_CODES = [c for c, _ in SUPPORTED_CURRENCIES]

SYMBOLS = {"AED": "AED", "USD": "$", "EUR": "€", "GBP": "£", "XAF": "FCFA", "XOF": "CFA", "SAR": "SAR", "QAR": "QAR", "KWD": "KWD", "CHF": "CHF"}


class ExchangeRate(models.Model):
    base = models.CharField(max_length=3, default="AED")
    quote = models.CharField(max_length=3)
    rate = models.DecimalField(max_digits=18, decimal_places=6, validators=[])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("base", "quote")

    def __str__(self):
        return f"1 {self.base} = {self.rate} {self.quote}"
