"""Promotion + commission services."""

from __future__ import annotations

from decimal import Decimal

from apps.listings.models import Listing

from .models import Commission, Promotion


def active_promotions(owner=None, type=None):
    qs = Promotion.objects.filter(status=Promotion.Status.ACTIVE)
    if owner is not None:
        qs = qs.filter(owner=owner)
    if type is not None:
        qs = qs.filter(type=type)
    return [p for p in qs if p.is_active]


def activate(user, promotion):
    """Activate a promotion. `FEATURED` sets `listing.featured`; `SPONSORED` marks sponsored. No payment taken."""
    promotion.status = Promotion.Status.ACTIVE
    promotion.save(update_fields=["status", "updated_at"])
    if promotion.type == Promotion.Type.FEATURED and promotion.listing_id:
        listing = Listing.objects.filter(pk=promotion.listing_id).first()
        if listing:
            listing.featured = True
            listing.save(update_fields=["featured", "updated_at"])
    return promotion


def end(user, promotion):
    promotion.status = Promotion.Status.ENDED
    promotion.save(update_fields=["status", "updated_at"])
    if promotion.type == Promotion.Type.FEATURED and promotion.listing_id:
        listing = Listing.objects.filter(pk=promotion.listing_id).first()
        if listing:
            listing.featured = False
            listing.save(update_fields=["featured", "updated_at"])
    return promotion


def record_commission(order=None, listing=None, owner=None, amount=Decimal("0"), rate=Decimal("2.00"), currency="AED", note=""):
    return Commission.objects.create(order=order, listing=listing, owner=owner, amount=amount, rate=rate, currency=currency, note=note)


def commission_for(order, rate=Decimal("2.00")):
    """Compute a `rate`% commission on an `apps.orders.Order`. Records `Commission`; does not move money."""
    order_total = getattr(order, "total", Decimal("0")) or Decimal("0")
    amount = (order_total * rate / Decimal("100")).quantize(Decimal("0.01"))
    owner = getattr(order, "seller", None) or getattr(order, "client", None)
    listing = order.items.first().listing if order.items.count() else None
    currency = getattr(order, "currency", "AED")
    comm = Commission.objects.create(
        order=order,
        listing=listing,
        owner=owner,
        amount=amount,
        rate=rate,
        currency=currency,
        status=Commission.Status.EARNED,
    )
    return comm


def mark_commission_paid(commission):
    commission.status = Commission.Status.PAID
    commission.save(update_fields=["status", "updated_at"])
    return commission


def discount_amount(subtotal, listing=None, user=None, query=""):
    """Best matching active `DISCOUNT` promotion percent applied to `subtotal`. Returns AED/listing-currency amount."""
    subtotal = Decimal(str(subtotal or 0))
    if subtotal <= 0:
        return Decimal("0")
    qs = Promotion.objects.filter(type=Promotion.Type.DISCOUNT, status=Promotion.Status.ACTIVE)
    best = Decimal("0")
    for promo in qs:
        if not promo.is_active:
            continue
        if promo.listing_id and listing is not None and promo.listing_id != listing.pk:
            continue
        if promo.listing_id and listing is None:
            continue
        pct = promo.discount_percent or Decimal("0")
        if pct > best:
            best = pct
    best = max(Decimal("0"), min(best, Decimal("100")))
    return (subtotal * best / Decimal("100")).quantize(Decimal("0.01"))


def campaign_spend(promotion, amount):
    promotion.spent = (promotion.spent or Decimal("0")) + Decimal(str(amount))
    promotion.save(update_fields=["spent", "updated_at"])
    return promotion


def within_budget(promotion, amount):
    amount = Decimal(str(amount or 0))
    if not promotion.budget or promotion.budget <= 0:
        return True
    return (promotion.spent or Decimal("0")) + amount <= promotion.budget
