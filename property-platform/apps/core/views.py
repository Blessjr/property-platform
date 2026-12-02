from django.core.exceptions import SuspiciousOperation
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render


def workspace_entry(request, workspace):
    if workspace not in ("client", "owner", "admin"):
        raise SuspiciousOperation("Unknown role workspace.")
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.is_superuser:
        return redirect("/superadmin/")
    if request.user.is_website_admin:
        expected_workspace = "admin"
    elif request.user.is_owner:
        expected_workspace = "owner"
    else:
        expected_workspace = "client"
    if workspace != expected_workspace:
        return redirect(f"/{expected_workspace}/")
    return redirect("dashboard:index")


def superadmin_login(request):
    return redirect("admin:login")


def superadmin_home(request):
    return redirect("admin:index")


def superadmin_compat(request, path):
    if path == "dashboard" or path.startswith("dashboard/"):
        target = "/django-admin/"
    elif path.startswith("django-admin/") or path.startswith("auth/"):
        target = f"/django-admin/{path.removeprefix('django-admin/')}"
    else:
        target = f"/{path.lstrip('/')}"
    query = request.META.get("QUERY_STRING")
    return HttpResponseRedirect(f"{target}?{query}" if query else target)


def permission_denied(request, exception=None):
    return render(request, "errors/403.html", status=403)


def not_found(request, exception=None):
    return render(request, "errors/404.html", status=404)


def server_error(request):
    return render(request, "errors/500.html", status=500)


def about(request):
    return render(request, "pages/about.html")


def terms(request):
    return render(request, "pages/terms.html")


def privacy(request):
    return render(request, "pages/privacy.html")


def accessibility(request):
    return render(request, "pages/accessibility.html")


def rera_disclaimer(request):
    return render(request, "pages/rera_disclaimer.html")
