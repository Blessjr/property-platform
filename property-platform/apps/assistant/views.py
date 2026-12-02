from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .services.description_writer import generate_description
from .services.search_parser import parse_query


@require_GET
def ai_search(request):
    """/assistant/search/?q=3 bedroom house to rent in Yaoundé under 300k -> filters for the map page."""
    return JsonResponse(parse_query(request.GET.get("q", "")))


@login_required
@require_POST
def ai_describe(request):
    """Draft a listing description from the form values (site owners only)."""
    if not request.user.can_publish:
        return HttpResponseForbidden()
    details = {key: request.POST.get(key, "").strip()[:200] for key in request.POST if key != "csrfmiddlewaretoken"}
    return JsonResponse({"description": generate_description(details)})
