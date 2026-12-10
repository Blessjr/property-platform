"""Fraud heuristics. Flags suspicious activity for admin review; nothing is auto-punished unless enabled."""

from __future__ import annotations

import hashlib
import re

from django.conf import settings

from apps.listings.models import Listing

from .models import FraudFlag


def _image_bytes_hash(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def image_hash(image_field) -> str | None:
    """SHA-256 of an uploaded image file, if readable."""
    if not image_field:
        return None

    try:
        if hasattr(image_field, "path"):
            return _image_bytes_hash(image_field.path)
    except (ValueError, NotImplementedError):
        return None
    # fall back to reading content
    try:
        image_field.open("rb")
        h = hashlib.sha256()
        for chunk in image_field.chunks():
            h.update(chunk)
        return h.hexdigest()
    except Exception:  # noqa: BLE001
        return None


def _flag(listing=None, user=None, reason="OTHER", severity="MEDIUM", score=50, details="", evidence=None):
    flag, _created = FraudFlag.objects.get_or_create(
        listing=listing,
        user=user,
        reason=reason,
        status=FraudFlag.Status.OPEN,
        defaults={"severity": severity, "score": score, "details": details[:2000], "evidence": evidence or []},
    )
    return flag


def find_duplicates(listing):
    """Flag duplicate titles/city + reused images for `listing`. Returns list of `FraudFlag`s created/found."""
    flags = []
    title_norm = re.sub(r"\s+", " ", (listing.title or "").strip().lower())
    if title_norm:
        dupes = Listing.objects.published().exclude(pk=listing.pk).filter(title__iexact=listing.title, city__iexact=listing.city or "").exists()
        if dupes:
            flags.append(
                _flag(listing=listing, reason=FraudFlag.Reason.DUPLICATE, score=55, details="Duplicate title + city as another published listing.")
            )
    return flags


def find_reused_images(listing):
    """Compare image hashes across other listings' images."""
    flags = []
    my_hashes = []
    for img in listing.images.all():
        digest = image_hash(img.image)
        if digest:
            my_hashes.append(digest)
    if not my_hashes:
        return flags
    for other in Listing.objects.published().exclude(pk=listing.pk).prefetch_related("images").iterator(chunk_size=50):
        for img in other.images.all():
            digest = image_hash(img.image)
            if digest and digest in my_hashes:
                flags.append(
                    _flag(
                        listing=listing,
                        reason=FraudFlag.Reason.REUSED_IMAGE,
                        severity="HIGH",
                        score=75,
                        details=f"Image reused from listing {other.pk}.",
                        evidence=[{"other_listing": other.pk, "sha256": digest}],
                    )
                )
                return flags
    return flags


def find_suspicious_pricing(listing):
    """Flag price far below comparable published listings in same category + city."""
    flags = []
    if listing.price is None or listing.price <= 0:
        return flags
    qs = Listing.objects.published().filter(category=listing.category, price__gt=0).exclude(pk=listing.pk)
    if listing.city:
        qs = qs.filter(city__iexact=listing.city)
    sample = list(qs.values_list("price", flat=True)[:50])
    if len(sample) >= 3:
        sample_sorted = sorted(float(p) for p in sample)
        median = sample_sorted[len(sample_sorted) // 2]
        if median > 0 and float(listing.price) < median * 0.3:
            flags.append(
                _flag(
                    listing=listing,
                    reason=FraudFlag.Reason.SUSPICIOUS_PRICING,
                    score=60,
                    details=f"Price {listing.price} far below local median {median:.0f}.",
                )
            )
    return flags


def find_repeated_reports(listing):
    try:
        from apps.disputes.models import Dispute

        n = Dispute.objects.filter(listing=listing).count()
    except Exception:  # noqa: BLE001
        n = 0
    if n >= 2:
        return [
            _flag(
                listing=listing,
                reason=FraudFlag.Reason.FRAUD_REPORTS,
                severity="HIGH",
                score=min(95, 50 + n * 10),
                details=f"{n} reports against this listing.",
            )
        ]
    return []


def scan_listing(listing):
    """Run heuristics. Returns all flags. Optionally auto-suspend when `FRAUD_AUTO_SUSPEND=True` + HIGH score."""
    flags = []
    flags += find_duplicates(listing)
    flags += find_reused_images(listing)
    flags += find_suspicious_pricing(listing)
    flags += find_repeated_reports(listing)
    high = [f for f in flags if f.severity == FraudFlag.Severity.HIGH or f.score >= 75]
    if high and getattr(settings, "FRAUD_AUTO_SUSPEND", False):
        from apps.listings.models import Listing as _Listing

        _Listing.objects.filter(pk=listing.pk).update(status=_Listing.Status.SUSPENDED)
        for f in high:
            f.auto_suspended = True
            f.save(update_fields=["auto_suspended", "updated_at"])
    return flags


def scan_recent(limit=50):
    count = 0
    for listing in Listing.objects.published().order_by("-created_at")[:limit]:
        if scan_listing(listing):
            count += 1
    return count
