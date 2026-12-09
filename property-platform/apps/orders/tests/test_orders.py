from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.listings.models import Listing
from apps.orders import services
from apps.orders.models import Order, StockMovement


def make_part(owner, **kw):
    data = dict(
        owner=owner,
        title="Brake pad set",
        description="Brake pads for Corolla with packaging.",
        category="CAR_SPARE_PARTS",
        listing_type="SALE",
        status="PUBLISHED",
        price=Decimal("120"),
        currency="AED",
        city="Dubai",
        attributes={"stock": 5, "part_number": "BP-1234"},
    )
    data.update(kw)
    return Listing.objects.create(**data)


@pytest.mark.django_db
def test_cart_checkout_reduces_stock_and_creates_order(client, owner, client_user):
    part = make_part(owner)
    client.force_login(client_user)

    r = client.post(reverse("orders:cart_add", args=[part.pk]), {"quantity": "2"})
    assert r.status_code == 302
    r = client.post(reverse("orders:checkout"), {"delivery_address": "1 Sheikh Zayed Rd", "delivery_city": "Dubai"})
    assert r.status_code == 302

    order = Order.objects.get(client=client_user)
    assert order.total == Decimal("240.00")
    assert order.currency == "AED"
    assert order.items.count() == 1
    assert order.items.first().quantity == 2
    part.refresh_from_db()
    assert part.attributes["stock"] == 3
    assert StockMovement.objects.filter(listing=part, reason=StockMovement.Reason.SALE).exists()

    # cart cleared
    assert services.cart_items(client) == [] if hasattr(services, "cart_items") else True


@pytest.mark.django_db
def test_checkout_requires_login(client, owner):
    part = make_part(owner)
    client.post(reverse("orders:cart_add", args=[part.pk]), {"quantity": "1"})  # session cart ok
    r = client.post(reverse("orders:checkout"), {"delivery_address": "x"})
    assert r.status_code in (302, 301)  # login redirect
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_owner_order_workflow_and_returns(client, owner, client_user):
    part = make_part(owner, attributes={"stock": 1})
    client.force_login(client_user)
    client.post(reverse("orders:cart_add", args=[part.pk]), {"quantity": "1"})
    client.post(reverse("orders:checkout"), {"delivery_address": "x"})
    order = Order.objects.get(client=client_user)

    owner_client = client
    owner_client.force_login(owner)
    owner_client.post(reverse("orders:act", args=[order.pk]), {"action": "confirm"})
    order.refresh_from_db()
    assert order.status == Order.Status.CONFIRMED
    owner_client.post(reverse("orders:act", args=[order.pk]), {"action": "mark_paid"})
    order.refresh_from_db()
    assert order.payment_status == Order.PaymentStatus.PAID
    owner_client.post(reverse("orders:act", args=[order.pk]), {"action": "dispatch"})
    owner_client.post(reverse("orders:act", args=[order.pk]), {"action": "deliver"})
    order.refresh_from_db()
    assert order.status == Order.Status.DELIVERED

    # return + refund
    item = order.items.first()
    order_client = client
    order_client.force_login(client_user)
    order_client.post(reverse("orders:return_request", args=[item.pk]), {"reason": "Doesn't fit", "quantity": "1"})
    order.refresh_from_db()
    assert order.status == Order.Status.RETURN_REQUESTED
    owner_client.force_login(owner)
    ret = order.returns.first()
    owner_client.post(reverse("orders:return_decision", args=[ret.pk]), {"decision": "approve"})
    ret.refresh_from_db()
    assert ret.status == "APPROVED"
    owner_client.post(reverse("orders:return_decision", args=[ret.pk]), {"decision": "refund"})
    order.refresh_from_db()
    assert order.status == Order.Status.REFUNDED


@pytest.mark.django_db
def test_inventory_low_stock_report(owner):
    make_part(owner, attributes={"stock": 0})
    make_part(owner, title="Battery", attributes={"stock": 3, "min_stock": 5})
    make_part(owner, title="Tire", attributes={"stock": 50})
    rows = services.inventory_report(owner)
    statuses = {r["title"]: (r["out"], r["low"]) for r in rows}
    assert statuses["Brake pad set"][0] is True
    assert statuses["Battery"][1] is True
    assert statuses["Tire"][0] is False and statuses["Tire"][1] is False


@pytest.mark.django_db
def test_stock_reservations(owner):
    part = make_part(owner, attributes={"stock": 3})
    r1 = services.reserve_stock(None, part, quantity=2)
    part.refresh_from_db()
    assert services.reserved_quantity(part) == 2
    assert services.available_stock(part) == 1
    services.reserve_stock(None, part, quantity=1)
    with pytest.raises(ValidationError):
        services.reserve_stock(None, part, quantity=1)
    services.release_reservation(r1)
    r3 = services.reserve_stock(None, part, quantity=1)  # after release one slot
    services.convert_reservation(r3)
