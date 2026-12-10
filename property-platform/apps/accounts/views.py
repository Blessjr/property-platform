from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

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
        # Two-factor authentication gate (conditional; doesn't affect accounts without 2FA).
        try:
            from .models import TwoFactorSecret

            two_factor = TwoFactorSecret.objects.filter(user=user, enabled=True, confirmed=True).first()
        except Exception:  # noqa: BLE001
            two_factor = None
        if two_factor:
            from django.conf import settings

            backends = list(getattr(settings, "AUTHENTICATION_BACKENDS", []) or ["django.contrib.auth.backends.ModelBackend"])
            self.request.session["two_factor_user_id"] = user.pk
            self.request.session["two_factor_workspace"] = workspace
            self.request.session["two_factor_backend"] = getattr(user, "backend", None) or (
                backends[0] if backends else "django.contrib.auth.backends.ModelBackend"
            )
            self.request.session["two_factor_remember"] = bool(form.cleaned_data.get("remember", False))
            self.request.session["two_factor_next"] = self.request.POST.get("next") or self.request.GET.get("next") or ""
            return render(self.request, "accounts/two_factor_verify.html", {"page_title": "Two-factor authentication"})
        response = super().form_valid(form)
        self.request.session.set_expiry(60 * 60 * 24 * 30 if form.cleaned_data.get("remember", False) else None)
        if getattr(user, "preferred_language", ""):
            self.request.session["_language"] = user.preferred_language
        return response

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
            user = user_form.save()
            if owner_form:
                owner_form.save()
            if user.preferred_language:
                request.session["_language"] = user.preferred_language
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


@login_required
def saved_addresses(request):
    from .models import SavedAddress

    if request.method == "POST":
        address = (request.POST.get("address") or "").strip()[:255]
        if address:
            make_default = request.POST.get("is_default") in ("1", "on", "true")
            obj = SavedAddress.objects.create(
                user=request.user,
                label=(request.POST.get("label") or "Home").strip()[:120],
                address=address,
                city=(request.POST.get("city") or "Dubai").strip()[:100],
                region=(request.POST.get("region") or "").strip()[:100],
                country=(request.POST.get("country") or "AE").strip().upper()[:2],
                is_default=make_default,
            )
            if make_default:
                request.user.saved_addresses.exclude(pk=obj.pk).update(is_default=False)
            messages.success(request, "Address saved.")
            return redirect("accounts:saved_addresses")
    return render(request, "accounts/saved_addresses.html", {"addresses": request.user.saved_addresses.all(), "page_title": "Saved addresses"})


@login_required
@require_POST
def delete_address(request, pk):

    request.user.saved_addresses.filter(pk=pk).delete()
    return redirect("accounts:saved_addresses")


@login_required
@require_POST
def delete_account(request):
    """Account deletion request. Requires explicit confirmation; hard-to-undo."""
    if request.POST.get("confirm", "").strip().upper() != "DELETE":
        messages.error(request, "Type DELETE to confirm account deletion.")
        return redirect("accounts:profile")
    user = request.user
    from django.contrib.auth import logout

    logout(request)
    user.delete()
    messages.success(request, "Your account has been deleted.")
    return redirect("listings:list")


def register_seller(request):
    """Public seller registration — active only when `SINGLE_OWNER_MODE` is disabled (multi-seller mode)."""
    from django.conf import settings
    from django.core.exceptions import PermissionDenied

    from .forms import SellerRegisterForm

    if getattr(settings, "SINGLE_OWNER_MODE", True):
        raise PermissionDenied("Single-owner mode is on; seller self-registration is disabled.")

    workspace = getattr(request, "workspace_role", None)
    if workspace and workspace != "client":
        return redirect(f"/{workspace}/accounts/login/")

    form = SellerRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard:owner_home")
    return render(request, "accounts/register_seller.html", {"form": form, "page_title": "Sell or advertise"})


@require_POST
def two_factor_verify(request):
    from .models import TwoFactorSecret
    from .two_factor import verify_backup_code, verify_totp

    user_id = request.session.get("two_factor_user_id")
    workspace = request.session.get("two_factor_workspace")
    backend = request.session.get("two_factor_backend")
    requested_next = request.session.get("two_factor_next", "")
    if not user_id:
        return redirect("accounts:login")
    user = User.objects.filter(pk=user_id, is_active=True).first()
    if user is None:
        request.session.pop("two_factor_user_id", None)
        request.session.pop("two_factor_workspace", None)
        request.session.pop("two_factor_backend", None)
        request.session.pop("two_factor_remember", None)
        request.session.pop("two_factor_next", None)
        return redirect("accounts:login")
    tf = TwoFactorSecret.objects.filter(user=user, enabled=True, confirmed=True).first()
    code = (request.POST.get("code") or "").strip()
    ok = False
    if tf:
        ok = verify_totp(tf.secret, code)
        if not ok:
            remaining = verify_backup_code(tf.backup_codes, code)
            if remaining is not None:
                tf.backup_codes = remaining
                tf.save(update_fields=["backup_codes", "updated_at"])
                ok = True
    if not ok:
        messages.error(request, "Invalid authentication code.")
        return render(request, "accounts/two_factor_verify.html", {"page_title": "Two-factor authentication", "error": True})

    request.session.pop("two_factor_user_id", None)
    request.session.pop("two_factor_workspace", None)
    request.session.pop("two_factor_backend", None)
    remember = bool(request.session.pop("two_factor_remember", False))
    request.session.pop("two_factor_next", None)

    from django.conf import settings

    backends = list(getattr(settings, "AUTHENTICATION_BACKENDS", []) or ["django.contrib.auth.backends.ModelBackend"])
    login(request, user, backend=backend or backends[0] or "django.contrib.auth.backends.ModelBackend")
    request.session.set_expiry(60 * 60 * 24 * 30 if remember else None)
    if getattr(user, "preferred_language", ""):
        request.session["_language"] = user.preferred_language

    if requested_next:
        from django.utils.http import url_has_allowed_host_and_scheme

        if url_has_allowed_host_and_scheme(
            requested_next,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(requested_next)

    view = SiteLoginView()
    view.request = request
    view.template_name = "accounts/login.html"
    view.request.workspace_role = workspace
    try:
        return redirect(view.get_success_url())
    except Exception:  # noqa: BLE001
        return redirect("dashboard:index")


@login_required
def two_factor_setup(request):
    from .models import TwoFactorSecret
    from .two_factor import generate_backup_codes, generate_secret, hash_backup_code, provisioning_uri

    tf, _ = TwoFactorSecret.objects.get_or_create(user=request.user, defaults={"secret": generate_secret()})
    if not tf.secret:
        tf.secret = generate_secret()
        tf.save(update_fields=["secret", "updated_at"])
    context = {
        "page_title": "Two-factor authentication",
        "secret": tf.secret,
        "provisioning_uri": provisioning_uri(tf.secret, request.user.get_username()),
        "enabled": tf.enabled and tf.confirmed,
        "backup_codes": [],
    }
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "confirm":
            from .two_factor import verify_totp

            if verify_totp(tf.secret, request.POST.get("code", "")):
                tf.enabled = True
                tf.confirmed = True
                backup_codes = generate_backup_codes()
                tf.backup_codes = [hash_backup_code(code) for code in backup_codes]
                tf.save(update_fields=["enabled", "confirmed", "backup_codes", "updated_at"])
                messages.success(request, "Two-factor authentication enabled. Save your backup codes.")
                context["backup_codes"] = backup_codes
            else:
                messages.error(request, "Invalid code. Try again.")
        elif action == "disable":
            tf.enabled = False
            tf.confirmed = False
            tf.backup_codes = []
            tf.save(update_fields=["enabled", "confirmed", "backup_codes", "updated_at"])
            messages.success(request, "Two-factor authentication disabled.")
        elif action == "regenerate_backup":
            backup_codes = generate_backup_codes()
            tf.backup_codes = [hash_backup_code(code) for code in backup_codes]
            tf.save(update_fields=["backup_codes", "updated_at"])
            context["backup_codes"] = backup_codes
    context["enabled"] = tf.enabled and tf.confirmed
    return render(request, "accounts/two_factor_setup.html", context)


@login_required
def active_sessions(request):
    from .session_tools import active_sessions as list_sessions

    current = request.session.session_key
    sessions = list_sessions(request.user, current_session_key=current)
    return render(request, "accounts/active_sessions.html", {"sessions": sessions, "page_title": "Active sessions"})


@login_required
@require_POST
def revoke_session(request):
    from .session_tools import revoke_session_by_digest

    session_id = request.POST.get("session_id", "").strip()
    if session_id:
        revoke_session_by_digest(request.user, session_id)
    return redirect("accounts:active_sessions")


@login_required
@require_POST
def revoke_other_sessions(request):
    from .session_tools import revoke_all_except

    revoke_all_except(request.user, keep_session_key=request.session.session_key)
    return redirect("accounts:active_sessions")
