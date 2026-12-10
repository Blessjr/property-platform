from decimal import Decimal

import pytest

from apps.currency import services


@pytest.mark.django_db
def test_conversion_direct_inverse_triangulate():
    services.set_rate("AED", "USD", Decimal("0.27"))
    services.set_rate("AED", "EUR", Decimal("0.25"))
    assert services.convert(Decimal("100"), "AED", "AED") == Decimal("100")
    assert services.convert(Decimal("100"), "AED", "USD") == Decimal("27.00")
    # inverse: USD -> AED uses reciprocal
    back = services.convert(Decimal("27"), "USD", "AED")
    assert back == Decimal("100.00")
    # triangulate USD -> EUR through AED
    cross = services.convert(Decimal("27"), "USD", "EUR")
    assert cross == Decimal("25.00")


@pytest.mark.django_db
def test_conversion_missing_rate_returns_none():
    assert services.convert(Decimal("1"), "AED", "USD") is None


@pytest.mark.django_db
def test_format_money_original_plus_estimate():
    services.set_rate("AED", "USD", Decimal("0.27"))
    text = services.format_money(Decimal("100"), "AED", convert_to="USD")
    assert "100" in text and "AED" in text and "USD" in text or "≈" in text
