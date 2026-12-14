from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def money(value, currency=""):
    """300000 -> '300,000 AED'. United Arab Emirates Dirham by default."""
    try:
        number = int(Decimal(str(value)).to_integral_value())
    except (InvalidOperation, ValueError, TypeError):
        return value
    return f"{number:,} {currency}".strip()


@register.filter
def attribute_label(value):
    """bedrooms -> 'Bedrooms'; area_m2 -> 'Area (m²)'."""
    label = str(value).replace("_", " ").strip()
    if label.lower().endswith(" m2"):
        label = f"{label[:-3]} (m²)"
    return label[:1].upper() + label[1:]
