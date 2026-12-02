from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def money(value, currency=""):
    """300000 -> '300 000 AED'. United Arab Emirates Dirham by default."""
    try:
        number = int(Decimal(str(value)).to_integral_value())
    except (InvalidOperation, ValueError, TypeError):
        return value
    text = f"{number:,}".replace(",", " ")
    return f"{text} {currency}".strip()
