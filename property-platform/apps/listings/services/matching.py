"""Matching saved-search alerts. Checks `SavedSearch` → `apps.notifications.notify`."""

from __future__ import annotations

from urllib.parse import parse_qsl

from django.utils import timezone

from apps.listings.models import SavedSearch
from apps.listings.services.search import search


def _params(saved: SavedSearch):
    params = dict(saved.filters or {})
    if not params and saved.querystring:
        raw = saved.querystring.lstrip("?")
        params.update(dict(parse_qsl(raw, keep_blank_values=False)))
    return params


def matching_results(saved: SavedSearch, only_new=True):
    """Return currently matching published listings; `only_new` filters to listings created since `last_matched_at`."""
    results = list(search(_params(saved)))
    if only_new and saved.last_matched_at:
        results = [l for l in results if l.created_at and l.created_at >= saved.last_matched_at]
    return results


def check_matching_alerts(user=None, only_new=True, send_email=False):
    """Notify saved-search owners about matching listings. Returns count of alerts sent."""
    from apps.notifications.services import notify

    qs = SavedSearch.objects.filter(notify=True).select_related("user")
    if user is not None:
        qs = qs.filter(user=user)
    sent = 0
    for saved in qs:
        matches = matching_results(saved, only_new=only_new)
        now = timezone.now()
        if matches:
            sample = matches[:3]
            titles = ", ".join(l.title for l in sample)
            notify(
                saved.user,
                kind="LISTING",
                title=f"New matching listings: {saved.name}"[:200],
                body=f"{len(matches)} matching listing(s). {titles}",
                url=sample[0].get_absolute_url() if sample else "",
                email=send_email,
            )
            sent += 1
        saved.last_matched_at = now
        saved.save(update_fields=["last_matched_at", "updated_at"])
    return sent
