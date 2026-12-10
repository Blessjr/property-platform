from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.orders.models import Order

from . import services
from .models import PaymentTransaction


@login_required
def payments_list(request):
    txs = PaymentTransaction.objects.select_related("order").all()
    if not request.user.is_platform_admin:
        txs = txs.filter(user=request.user)
    return render(
        request,
        "payments/list.html",
        {"transactions": txs[:200], "page_title": "Transactions and payments", "summary": services.payment_summary(request.user)},
    )


@login_required
@require_POST
def order_checkout_payment(request, pk):
    """Create a `PaymentTransaction` for an `apps.orders.Order`. PSP checkout if configured."""
    order = get_object_or_404(Order, pk=pk)
    if order.client_id != request.user.pk and not request.user.is_platform_admin:
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied
    tx = services.create_transaction(
        request.user,
        order.total,
        currency=order.currency,
        order=order,
        method=request.POST.get("method", "MANUAL"),
        kind="ORDER",
        idempotency_key=f"order-{order.reference}-{order.pk}",
        note=order.reference,
        provider=services.psp_config().get("provider", ""),
    )
    checkout = services.create_checkout(tx, success_url=request.build_absolute_uri("/payments/"), cancel_url=request.build_absolute_uri("/payments/"))
    if checkout.get("checkout_url"):
        return redirect(checkout["checkout_url"])
    messages.info(request, checkout.get("reason", "Payment recorded. No external payment processor configured."))
    return redirect("payments:list")


@csrf_exempt
@require_POST
def webhook(request, provider=""):
    """Provider webhook. Verifies `PAYMENT_WEBHOOK_SECRET` HMAC-SHA256 signature header when present."""
    secret = services.psp_config().get("webhook_secret", "")
    signature = (
        request.META.get("HTTP_X_SIGNATURE") or request.META.get("HTTP_STRIPE_SIGNATURE") or request.META.get("HTTP_X_HUB_SIGNATURE_256") or ""
    )
    payload = request.body
    if not secret:
        return _json_error("Payment webhook secret is not configured.", status=503)
    if not services.verify_hmac_signature(payload, signature, secret):
        return _json_error("Invalid webhook signature.", status=400)
    try:
        data = __import__("json").loads(payload.decode("utf-8") or "{}")
    except Exception:  # noqa: BLE001
        data = {}
    services.handle_webhook(
        provider or services.psp_config().get("provider", ""),
        payload,
        event_type=data.get("type") or data.get("event") or request.POST.get("type", ""),
        provider_reference=data.get("provider_reference") or data.get("id") or request.POST.get("provider_reference", ""),
        transaction_reference=data.get("transaction_reference") or request.POST.get("transaction_reference", ""),
        verified=True,
    )
    return _json_ok()


def _json_ok():
    from django.http import JsonResponse

    return JsonResponse({"ok": True})


def _json_error(message, status=400):
    from django.http import JsonResponse

    return JsonResponse({"ok": False, "error": message}, status=status)
