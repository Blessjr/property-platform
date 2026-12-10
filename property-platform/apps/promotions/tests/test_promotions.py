from decimal import Decimal

import pytest
from django.utils import timezone

from apps.promotions import services
from apps.promotions.models import Commission, Promotion


@pytest.mark.django_db
def test_discount_amount_and_best_match(owner, make_listing):
    listing = make_listing(owner=owner, currency="AED")
    Promotion.objects.create(
        owner=owner, title="10 off", type=Promotion.Type.DISCOUNT, status=Promotion.Status.ACTIVE, discount_percent=Decimal("10")
    )
    Promotion.objects.create(
        owner=owner, title="20 off", type=Promotion.Type.DISCOUNT, status=Promotion.Status.ACTIVE, discount_percent=Decimal("20")
    )
    assert services.discount_amount(Decimal("100"), listing, owner) == Decimal("20.00")


@pytest.mark.django_db
def test_scheduling_is_active(owner):
    p = Promotion.objects.create(
        owner=owner, title="Future", type=Promotion.Type.BOOST, status=Promotion.Status.ACTIVE, starts_at=timezone.now() + timezone.timedelta(days=1)
    )
    assert not p.is_active
    p2 = Promotion.objects.create(
        owner=owner,
        title="Live",
        type=Promotion.Type.BOOST,
        status=Promotion.Status.ACTIVE,
        starts_at=timezone.now() - timezone.timedelta(days=1),
        ends_at=timezone.now() + timezone.timedelta(days=1),
    )
    assert p2.is_active
    p3 = Promotion.objects.create(owner=owner, title="Paused", type=Promotion.Type.BOOST, status=Promotion.Status.PAUSED)
    assert not p3.is_active


@pytest.mark.django_db
def test_featured_activation_and_commission(owner, make_listing):
    listing = make_listing(owner=owner)
    p = Promotion.objects.create(owner=owner, listing=listing, title="Feature", type=Promotion.Type.FEATURED)
    services.activate(owner, p)
    listing.refresh_from_db()
    assert listing.featured is True
    services.end(owner, p)
    listing.refresh_from_db()
    assert listing.featured is False
    comm = services.record_commission(listing=listing, owner=owner, amount=Decimal("25"), rate=Decimal("2"), currency="AED")
    assert comm.amount == Decimal("25.00")
    services.mark_commission_paid(comm)
    comm.refresh_from_db()
    assert comm.status == Commission.Status.PAID


@pytest.mark.django_db
def test_campaign_budget(owner):
    p = Promotion.objects.create(owner=owner, title="Camp", type=Promotion.Type.CAMPAIGN, budget=Decimal("100"), spent=Decimal("50"))
    assert services.within_budget(p, Decimal("50"))
    assert not services.within_budget(p, Decimal("51"))
    services.campaign_spend(p, Decimal("10"))
    p.refresh_from_db()
    assert p.spent == Decimal("60.00")
