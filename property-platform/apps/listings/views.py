from django.contrib.auth.decorators import login_required
from django.db.models import Count, F
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.applications.forms import ApplicationForm
from apps.applications.models import Application
from apps.appointments.forms import VisitRequestForm
from apps.inquiries.forms import InquiryForm
from apps.messaging.forms import MessageForm
from apps.messaging.models import Conversation
from apps.social.models import Review

from .forms import SearchFilterForm
from .models import Favorite, Listing, ListingView
from .services.map import map_properties_for
from .services.search import search
from .services.suggestions import recently_searched, recently_viewed, record_recently_searched, record_recently_viewed, search_suggestions


def _active_banners():
    results = []
    try:
        from apps.content.models import Banner

        for b in Banner.objects.filter(active=True, position__in=(Banner.Position.HOME_TOP, Banner.Position.HOME)).order_by("order"):
            if b.is_active:
                results.append(b)
    except Exception:
        pass
    try:
        from apps.promotions.models import Promotion

        for p in Promotion.objects.filter(type=Promotion.Type.BANNER, status=Promotion.Status.ACTIVE):
            if p.is_active:
                results.append(p)
    except Exception:
        pass
    return results[:3]


def _recommendations(request):
    try:
        from apps.recommendations.services import recommend

        return recommend(user=request.user if request.user.is_authenticated else None, request=request, limit=6)
    except Exception:  # noqa: BLE001
        return []


def listing_list(request):
    """Public homepage and searchable property listing."""
    published = Listing.objects.published()
    search_results = search(request.GET)
    record_recently_searched(request, request.GET.get("q") or request.GET.get("city") or request.GET.get("category"))
    locations = published.values("city").annotate(listing_count=Count("id")).order_by("-listing_count", "city")[:6]
    return render(
        request,
        "listings/list.html",
        {
            "filter_form": SearchFilterForm(request.GET or None),
            "search_results": search_results,
            "map_properties": map_properties_for(search_results, request.user),
            "featured_listings": published.select_related("owner__owner_profile").prefetch_related("images")[:6],
            "published_count": published.count(),
            "categories": Listing.Category.choices,
            "popular_locations": locations,
            "approved_reviews": Review.objects.filter(status=Review.Status.APPROVED).select_related("user")[:3],
            "recently_viewed": recently_viewed(request, limit=4),
            "recently_searched": recently_searched(request, limit=6),
            "promotional_banners": _active_banners(),
            "recommendations": _recommendations(request),
        },
    )


@never_cache
def listing_detail(request, pk):
    record_recently_viewed(request, pk)
    listing = get_object_or_404(Listing.objects.select_related("owner__owner_profile").prefetch_related("images"), pk=pk)
    user = request.user
    is_staff_view = user.is_authenticated and (user.is_platform_admin or listing.owner_id == user.pk)
    if not listing.is_published and not is_staff_view:
        raise Http404
    if listing.is_published and not (user.is_authenticated and listing.owner_id == user.pk):
        Listing.objects.filter(pk=pk).update(views=F("views") + 1)
        session_key = request.session.session_key or ""
        if not session_key:
            request.session.save()
            session_key = request.session.session_key or ""
        ListingView.objects.create(
            listing=listing,
            viewer=user if user.is_authenticated else None,
            session_key=session_key,
        )

    profile = getattr(listing.owner, "owner_profile", None)
    social_links = []
    if profile:
        social_links = [(link, link.contact_url(listing, request)) for link in profile.social_links.all()]

    similar = Listing.objects.published().filter(category=listing.category, city=listing.city).exclude(pk=listing.pk).prefetch_related("images")[:3]
    ctx = {
        "listing": listing,
        "show_exact_address": is_staff_view or listing.exact_location_public,
        "map_properties": map_properties_for([listing], user),
        "profile": profile,
        "social_links": social_links,
        "similar": similar,
        "inquiry_form": InquiryForm(),
        "is_favorite": user.is_authenticated and Favorite.objects.filter(user=user, listing=listing).exists(),
        "can_interact": listing.is_published and user.is_authenticated and listing.owner_id != user.pk,
    }
    if ctx["can_interact"]:
        ctx.update(
            {
                "message_form": MessageForm(),
                "visit_form": VisitRequestForm(),
                "application_form": ApplicationForm(listing=listing),
                "conversation": Conversation.objects.filter(listing=listing, client=user).first(),
                "open_application": Application.objects.filter(listing=listing, applicant=user, status__in=Application.ACTIVE_STATUSES).first(),
            }
        )
    return render(request, "listings/detail.html", ctx)


@login_required
@require_POST
def toggle_favorite(request, pk):
    listing = get_object_or_404(Listing.objects.published(), pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, listing=listing)
    if not created:
        favorite.delete()
    return redirect(request.POST.get("next") or listing.get_absolute_url())


@login_required
def favorites(request):
    items = Listing.objects.published().filter(favorites__user=request.user).prefetch_related("images")
    return render(request, "dashboard/client/saved.html", {"listings": items, "page_title": "Saved properties"})


# ------------------------------- saved searches + suggestions -------------------------------
from django.http import JsonResponse  # noqa: E402
from django.views.decorators.http import require_GET  # noqa: E402

from .models import SavedSearch  # noqa: E402


@login_required
def saved_searches(request):
    searches = SavedSearch.objects.filter(user=request.user)
    return render(request, "listings/saved_searches.html", {"searches": searches, "page_title": "Saved searches"})


@login_required
@require_POST
def save_search(request):
    name = (request.POST.get("name") or "").strip()[:120] or "Saved search"
    querystring = (request.POST.get("querystring") or request.META.get("QUERY_STRING", ""))[:500]
    filters = {k: v for k, v in request.POST.items() if k in _SEARCH_KEYS and v}
    notify = request.POST.get("notify", "1") in ("1", "true", "on", "yes")
    obj, created = SavedSearch.objects.update_or_create(
        user=request.user,
        name=name,
        defaults={"querystring": querystring, "filters": filters, "notify": notify},
    )
    if created:
        from django.contrib import messages

        messages.success(request, "Search saved. You'll be notified of matching listings when enabled.")
    return redirect("listings:saved_searches")


_SEARCH_KEYS = ("q", "category", "type", "city", "country", "min_price", "max_price", "min_bedrooms", "sort")


@login_required
@require_POST
def delete_saved_search(request, pk):
    SavedSearch.objects.filter(pk=pk, user=request.user).delete()
    return redirect("listings:saved_searches")


@require_GET
def suggest(request):
    query = request.GET.get("q", "")[:300]
    if query:
        from .services.suggestions import record_recently_searched

        record_recently_searched(request, query)
    data = search_suggestions(query)
    data["recently_searched"] = recently_searched(request)
    return JsonResponse(data)
