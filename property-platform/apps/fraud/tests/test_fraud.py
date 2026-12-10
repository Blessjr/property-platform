from decimal import Decimal

import pytest

from apps.fraud import services
from apps.fraud.models import FraudFlag


@pytest.mark.django_db
def test_duplicate_detection(owner, make_listing):
    make_listing(owner=owner, title="Corolla brake", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("50"))
    second = make_listing(owner=owner, title="Corolla brake", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("60"))
    flags = services.scan_listing(second)
    assert any(f.reason == FraudFlag.Reason.DUPLICATE for f in flags)


@pytest.mark.django_db
def test_suspicious_pricing(owner, make_listing):
    make_listing(owner=owner, title="Brake A", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("100"))
    make_listing(owner=owner, title="Brake B", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("110"))
    make_listing(owner=owner, title="Brake C", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("120"))
    cheap = make_listing(owner=owner, title="Brake D cheap", city="Dubai", category="CAR_SPARE_PARTS", price=Decimal("10"))
    flags = services.scan_listing(cheap)
    assert any(f.reason == FraudFlag.Reason.SUSPICIOUS_PRICING for f in flags)


@pytest.mark.django_db
def test_reused_image(owner, make_listing, png_file, tmp_path):
    a = make_listing(owner=owner, title="A", city="Dubai")
    b = make_listing(owner=owner, title="B", city="Dubai")
    # create two listing images sharing the SAME file content
    from apps.listings.models import ListingImage

    content = png_file("x.png").read()
    from django.core.files.uploadedfile import SimpleUploadedFile

    ListingImage.objects.create(listing=a, image=SimpleUploadedFile("a.png", content, content_type="image/png"))
    ListingImage.objects.create(listing=b, image=SimpleUploadedFile("b.png", content, content_type="image/png"))
    flags = services.scan_listing(b)
    assert any(f.reason == FraudFlag.Reason.REUSED_IMAGE for f in flags)
