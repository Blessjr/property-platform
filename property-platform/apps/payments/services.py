from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from decimal import Decimal

from .models import PaymentTransaction, Receipt, Refund


# ------------------------------- PSP configuration -------------------------------
def psp_config():
    return {
        "provider": os.environ.get("PAYMENT_PROVIDER", ""),
        "secret_key": os.environ.get("PAYMENT_SECRET_KEY", ""),
        "publishable_key": os.environ.get("PAYMENT_PUBLISHABLE_KEY", ""),
        "webhook_secret": os.environ.get("PAYMENT_WEBHOOK_SECRET", ""),
        "currency": os.environ.get("PAYMENT_CURRENCY", "AED"),
    }


def psp_available() -> bool:
    cfg = psp_config()
    return bool(cfg["provider"] and cfg["secret_key"])


# ------------------------------- core -------------------------------
def create_transaction(user, amount, *, currency="AED", order=None, method="MANUAL", kind="ORDER", idempotency_key=None, note="", provider=""):
    amount = Decimal(str(amount or 0))
    if amount < 0:
        raise ValueError("Amount must not be negative.")
    key = idempotency_key or ("PAY-IDEM-" + secrets.token_hex(12))
    existing = PaymentTransaction.objects.filter(idempotency_key=key).first()
    if existing:
        return existing
    tx = PaymentTransaction.objects.create(
        user=user,
        amount=amount,
        currency=(currency or "AED").upper(),
        order=order,
        method=method,
        kind=kind,
        idempotency_key=key,
        note=note[:500],
        provider=provider,
    )
    return tx


def create_checkout(transaction, *, success_url="", cancel_url=""):
    """Create a provider checkout session when PSP is configured; otherwise leave recorded + return instructions."""
    if not psp_available():
        return {"ok": False, "reason": "No payment provider configured.", "transaction": transaction.reference}
    provider = psp_config()["provider"].lower()
    # Provider-specific wiring would go here (Stripe Checkout Session, PayPal Order, Checkout.com payment link,
    # Network International NGenius payment, PayTabs create_paypage...). Not called without keys.
    return {"ok": False, "reason": f"Provider '{provider}' not wired.", "transaction": transaction.reference}


def mark_succeeded(transaction, provider_reference="", receipt_url=""):
    transaction.status = PaymentTransaction.Status.SUCCEEDED
    transaction.provider_reference = provider_reference or transaction.provider_reference
    if receipt_url:
        transaction.receipt_url = receipt_url
    transaction.save(update_fields=["status", "provider_reference", "receipt_url", "updated_at"])
    issue_receipt(transaction)
    if transaction.order_id:
        order = transaction.order
        order.payment_status = order.PaymentStatus.PAID
        order.status = order.Status.PAID
        order.save(update_fields=["payment_status", "status", "updated_at"])
        from apps.orders.models import Payment as OrderPayment

        OrderPayment.objects.create(
            order=order,
            amount=transaction.amount,
            currency=transaction.currency,
            status=OrderPayment.Status.PAID,
            transaction_reference=transaction.reference,
            recorded_by=transaction.user,
        )
    return transaction


def mark_failed(transaction, note=""):
    transaction.status = PaymentTransaction.Status.FAILED
    transaction.note = (transaction.note + "\n" + note).strip()[:500]
    transaction.save(update_fields=["status", "note", "updated_at"])
    if transaction.order_id:
        order = transaction.order
        order.payment_status = order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])
    return transaction


def refund(transaction, amount=None, *, reason="", user=None):
    amount = Decimal(str(amount if amount is not None else transaction.amount - transaction.amount_refunded))
    if amount <= 0:
        raise ValueError("Refund amount must be positive.")
    if transaction.amount_refunded + amount > transaction.amount:
        raise ValueError("Refund exceeds captured amount.")
    rec = Refund.objects.create(transaction=transaction, amount=amount, reason=reason[:500], recorded_by=user, status=Refund.Status.REQUESTED)
    return rec


def approve_refund(refund_obj, *, user=None, provider_reference=""):
    refund_obj.status = Refund.Status.REFUNDED
    refund_obj.provider_reference = provider_reference
    refund_obj.save(update_fields=["status", "provider_reference", "updated_at"])
    tx = refund_obj.transaction
    tx.amount_refunded = tx.amount_refunded + refund_obj.amount
    tx.status = PaymentTransaction.Status.REFUNDED if tx.amount_refunded >= tx.amount else PaymentTransaction.Status.PARTIALLY_REFUNDED
    tx.save(update_fields=["amount_refunded", "status", "updated_at"])
    if tx.order_id:
        order = tx.order
        order.payment_status = order.PaymentStatus.REFUNDED
        order.status = order.Status.REFUNDED
        order.save(update_fields=["payment_status", "status", "updated_at"])
        from apps.orders.models import Payment as OrderPayment

        OrderPayment.objects.create(
            order=order,
            amount=refund_obj.amount,
            currency=tx.currency,
            status=OrderPayment.Status.REFUNDED,
            transaction_reference=refund_obj.provider_reference or tx.reference,
            recorded_by=user,
        )
    return refund_obj


def reject_refund(refund_obj):
    refund_obj.status = Refund.Status.REJECTED
    refund_obj.save(update_fields=["status", "updated_at"])
    return refund_obj


def issue_receipt(transaction):
    if hasattr(transaction, "receipt"):
        return transaction.receipt
    receipt_number = transaction.receipt_number or ("RCP-" + secrets.token_hex(5).upper())
    issued_to = transaction.user.get_username() if transaction.user else "Customer"
    line_items = []
    if transaction.order_id and transaction.order:
        line_items = [{"title": i.title_snapshot, "quantity": i.quantity, "unit_price": str(i.unit_price)} for i in transaction.order.items.all()]
    return Receipt.objects.create(
        transaction=transaction,
        receipt_number=receipt_number,
        issued_to=issued_to,
        amount=transaction.amount,
        currency=transaction.currency,
        line_items=line_items,
    )


# ------------------------------- webhooks + signature -------------------------------
def verify_hmac_signature(payload: bytes, signature: str, secret: str, algorithm="sha256") -> bool:
    """Verify an HMAC `sha256` webhook signature. Supports `sha256=...` prefixed header values."""
    if not payload or not signature or not secret:
        return False
    provided = signature.split("=", 1)[1] if "=" in signature else signature
    provided = provided.strip()
    digest = hmac.new(secret.encode("utf-8"), payload, getattr(hashlib, algorithm)).hexdigest()
    return hmac.compare_digest(digest, provided)


def handle_webhook(provider, payload, event_type="", provider_reference="", transaction_reference="", verified=False):
    """Minimal verified webhook dispatcher. `verified` must already have checked PSP signature."""
    if not verified:
        raise PermissionError("Unverified webhook.")
    tx = (
        PaymentTransaction.objects.filter(reference=transaction_reference).first()
        or PaymentTransaction.objects.filter(provider_reference=provider_reference).first()
    )
    if tx is None:
        return {"ok": False, "reason": "transaction not found"}
    event = (event_type or "").lower()
    if any(k in event for k in ("succeed", "complete", "paid", "capture")) and not any(k in event for k in ("fail", "cancel")):
        mark_succeeded(tx, provider_reference=provider_reference)
    elif any(k in event for k in ("fail", "cancel", "declined")):
        mark_failed(tx, note=event_type)
    elif any(k in event for k in ("refund",)) and any(k in event for k in ("succeed", "complete", "paid")):
        pass
    return {"ok": True, "status": tx.status}


# ------------------------------- reports -------------------------------
def payment_summary(user=None):
    qs = PaymentTransaction.objects.all()
    if user is not None and not user.is_platform_admin and user.is_authenticated:
        qs = qs.filter(user=user)
    succeeded = qs.filter(status=PaymentTransaction.Status.SUCCEEDED)
    return {
        "total_transactions": qs.count(),
        "succeeded": succeeded.count(),
        "failed": qs.filter(status=PaymentTransaction.Status.FAILED).count(),
        "refunded": qs.filter(status__in=(PaymentTransaction.Status.REFUNDED, PaymentTransaction.Status.PARTIALLY_REFUNDED)).count(),
        "amount_by_currency": {},  # intentionally not converted; `apps.currency` + explicit reconciliation
    }
