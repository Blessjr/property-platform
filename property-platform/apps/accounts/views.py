from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import LoginForm, OwnerProfileForm, ProfileForm, RegisterForm, StyledPasswordChangeForm
from .models import OwnerProfile, User


class SiteLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        workspace = getattr(self.request, "workspace_role", None)
        expected_roles = {
            "client": User.Role.CLIENT,
            "owner": User.Role.OWNER,
            "admin": User.Role.WEBSITE_ADMIN,
        }
        expected_role = expected_roles.get(workspace)
        if expected_role and (user.is_superuser or user.role != expected_role):
            form.add_error(None, f"This account cannot sign in through the {workspace} workspace.")
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_success_url(self):
        user = self.request.user
        workspace = getattr(self.request, "workspace_role", None)
        expected_roles = {
            "client": User.Role.CLIENT,
            "owner": User.Role.OWNER,
            "admin": User.Role.WEBSITE_ADMIN,
        }
        expected_role = expected_roles.get(workspace)
        if expected_role and (user.is_superuser or user.role != expected_role):
            if user.is_superuser:
                return "/superadmin/"
            if user.is_website_admin:
                return "/admin/"
            return "/owner/" if user.is_owner else "/client/"
        return super().get_success_url()


class SitePasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = StyledPasswordChangeForm
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Password changed.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        return super().get_context_data(page_title="Change password", **kwargs)


def register(request):
    workspace = getattr(request, "workspace_role", None)
    if workspace and workspace != "client":
        return redirect(f"/{workspace}/accounts/login/")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard:client_home")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    user_form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user, prefix="u")
    owner_profile = OwnerProfile.objects.filter(user=request.user).first() if request.user.is_owner else None
    owner_form = OwnerProfileForm(request.POST or None, request.FILES or None, instance=owner_profile, prefix="o") if owner_profile else None
    if request.method == "POST":
        forms_ok = user_form.is_valid() and (owner_form is None or owner_form.is_valid())
        if forms_ok:
            user_form.save()
            if owner_form:
                owner_form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"user_form": user_form, "owner_form": owner_form, "page_title": "My profile"})


# ------------------------------- verification center -------------------------------
@login_required
def verification(request):
    from .models import VerificationRequest

    if request.method == "POST":
        scope = request.POST.get("scope") or VerificationRequest.Scope.IDENTITY
        doc_type = request.POST.get("doc_type") or VerificationRequest.DocType.OTHER
        note = (request.POST.get("note") or "").strip()[:500]
        document = request.FILES.get("document")
        req = VerificationRequest.objects.create(
            user=request.user, scope=scope, doc_type=doc_type, note=note, status=VerificationRequest.Status.PENDING
        )
        if document:
            # validate size <= 5MB
            if document.size > 5 * 1024 * 1024:
                req.delete()
                messages.error(request, "Document must be 5 MB or smaller.")
                return redirect("accounts:verification")
            req.document.save(document.name, document, save=True)
        messages.success(request, "Verification request submitted.")
        return redirect("accounts:verification")
    return render(
        request,
        "accounts/verification.html",
        {
            "page_title": "Verification",
            "scope_choices": VerificationRequest.Scope.choices,
            "doc_choices": VerificationRequest.DocType.choices,
            "requests": VerificationRequest.objects.filter(user=request.user),
        },
    )
