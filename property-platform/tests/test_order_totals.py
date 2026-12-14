from decimal import Decimal

from apps.orders.models import Order, OrderItem


def test_recompute_totals(client_user, make_listing):
    order = Order.objects.create(client=client_user, shipping=Decimal("50"), discount=Decimal("10"))
    listing = make_listing()
    OrderItem.objects.create(order=order, listing=listing, title_snapshot=listing.title, unit_price=Decimal("100"), quantity=2)

    order.recompute_totals()
    order.refresh_from_db()

    assert order.subtotal == Decimal("200")
    assert order.total == Decimal("240")
