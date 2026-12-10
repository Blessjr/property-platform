"""Currency conversion + preference + formatting."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from .models import CURRENCY_CODES, SUPPORTED_CURRENCIES, SYMBOLS, ExchangeRate

DEFAULT_CURRENCY = "AED"


def normalize(code):
    code = (code or "").strip().upper()
    return code if code in CURRENCY_CODES or len(code) == 3 else DEFAULT_CURRENCY


def supported_currency_choices():
    return SUPPORTED_CURRENCIES


def symbol(code):
    return SYMBOLS.get((code or "").upper(), (code or "").upper())


def set_rate(base, quote, rate):
    base = base.upper()
    quote = quote.upper()
    obj, _ = ExchangeRate.objects.update_or_create(base=base, quote=quote, defaults={"rate": Decimal(str(rate))})
    return obj


def get_rate(base, quote):
    base = (base or DEFAULT_CURRENCY).upper()
    quote = (quote or base).upper()
    if base == quote:
        return Decimal("1")
    direct = ExchangeRate.objects.filter(base=base, quote=quote).first()
    if direct:
        return direct.rate
    inverse = ExchangeRate.objects.filter(base=quote, quote=base).first()
    if inverse and inverse.rate:
        return Decimal("1") / inverse.rate
    # triangulate through AED
    if base != DEFAULT_CURRENCY and quote != DEFAULT_CURRENCY:
        a = get_rate(base, DEFAULT_CURRENCY)
        b = get_rate(DEFAULT_CURRENCY, quote)
        if a and b:
            return a * b
    return None


def convert(amount, source=DEFAULT_CURRENCY, target=DEFAULT_CURRENCY):
    """Convert `amount` from `source` to `target`. Returns `None` if no rate. Original currency stays preserved."""
    try:
        value = Decimal(str(amount or 0))
    except (InvalidOperation, ValueError):
        return None
    source = (source or DEFAULT_CURRENCY).upper()
    target = (target or source).upper()
    if source == target:
        return value
    rate = get_rate(source, target)
    if rate is None:
        return None
    return (value * rate).quantize(Decimal("0.01"))


def format_money(amount, currency=DEFAULT_CURRENCY, convert_to=None):
    """Format `amount` in `currency`, optionally showing a converted estimate + original clearly."""
    try:
        original = Decimal(str(amount or 0)).to_integral_value()
    except (InvalidOperation, ValueError, TypeError):
        return str(amount)
    cur = (currency or DEFAULT_CURRENCY).upper()
    sym = symbol(cur)
    text = f"{sym} {original:,}" if sym != cur else f"{original:,} {cur}"
    if convert_to and convert_to.upper() != cur:
        converted = convert(original, cur, convert_to)
        if converted is not None:
            text += f" (≈ {symbol(convert_to)} {converted:,.0f})"
    return text
