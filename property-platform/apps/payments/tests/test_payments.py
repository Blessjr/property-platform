import hashlib
import hmac
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.orders.models import Order
from apps.orders.models import Payment as OrderPayment
from apps.payments import services
from apps.payments.models import PaymentTransaction, Receipt


def _order(user, **kw):
    data = dict(client=user, currency="AED", total=Decimal("100"), subtotal=Decimal("100"), seller=user, reference="ORD-T1")
    data.update(kw)
    return Order.objects.create(**data)


@pytest.mark.django_db
def test_create_transaction_idempotency(client_user):
    key = "abc123"
    a = services.create_transaction(client_user, Decimal("100"), currency="AED", idempotency_key=key)
    b = services.create_transaction(client_user, Decimal("100"), currency="AED", idempotency_key=key)
    assert a.pk == b.pk
    assert PaymentTransaction.objects.filter(idempotency_key=key).count() == 1


@pytest.mark.django_db
def test_mark_succeeded_creates_receipt_and_order_payment(client_user):
    order = _order(client_user)
    tx = services.create_transaction(client_user, order.total, currency=order.currency, order=order, kind="ORDER")
    services.mark_succeeded(tx, provider_reference="pi_123")
    order.refresh_from_db()
    assert order.payment_status == Order.PaymentStatus.PAID
    assert order.status == Order.Status.PAID
    assert OrderPayment.objects.filter(order=order, status=OrderPayment.Status.PAID).exists()
    receipt = Receipt.objects.get(transaction=tx)
    assert receipt.amount == order.total
    assert receipt.receipt_number


@pytest.mark.django_db
def test_refund_partial_and_full(client_user):
    tx = services.create_transaction(client_user, Decimal("100"))
    services.mark_succeeded(tx)
    r1 = services.refund(tx, Decimal("30"), reason="partial")
    services.approve_refund(r1, user=client_user, provider_reference="re_1")
    tx.refresh_from_db()
    assert tx.amount_refunded == Decimal("30.00")
    assert tx.status == PaymentTransaction.Status.PARTIALLY_REFUNDED
    r2 = services.refund(tx, Decimal("70"), reason="rest")
    services.approve_refund(r2, user=client_user)
    tx.refresh_from_db()
    assert tx.amount_refunded == Decimal("100.00")
    assert tx.status == PaymentTransaction.Status.REFUNDED
    with pytest.raises(ValueError):
        services.refund(tx, Decimal("1"))


@pytest.mark.django_db
def test_mark_failed(client_user):
    tx = services.create_transaction(client_user, Decimal("50"), order=_order(client_user))
    services.mark_failed(tx, note="card declined")
    tx.refresh_from_db()
    assert tx.status == PaymentTransaction.Status.FAILED
    assert tx.order.payment_status == Order.PaymentStatus.FAILED


def test_verify_hmac_signature():
    payload = b'{"type":"payment_succeeded"}'
    secret = "whsec_test"
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert services.verify_hmac_signature(payload, sig, secret)
    assert services.verify_hmac_signature(payload, "sha256=" + sig, secret)
    assert not services.verify_hmac_signature(payload, "nope", secret)


@pytest.mark.django_db
def test_webhook_verified_dispatch(client_user):
    tx = services.create_transaction(client_user, Decimal("10"))
    services.handle_webhook("test", b"{}", event_type="payment_succeeded", transaction_reference=tx.reference, verified=True)
    tx.refresh_from_db()
    assert tx.status == PaymentTransaction.Status.SUCCEEDED
    with pytest.raises(PermissionError):
        services.handle_webhook("test", b"{}", event_type="payment_succeeded", verified=False)


@pytest.mark.django_db
def test_payments_list_and_order_pay(client, client_user):
    order = _order(client_user)
    client.force_login(client_user)
    r = client.get(reverse("payments:list"))
    assert r.status_code == 200
    r = client.post(reverse("payments:order_pay", args=[order.pk]), {"method": "MANUAL"})
    assert r.status_code == 302
    assert PaymentTransaction.objects.filter(order=order).exists()


@pytest.mark.django_db
def test_webhook_signature_required_when_secret(monkeypatch, client, client_user):
    tx = services.create_transaction(client_user, Decimal("10"))
    monkeypatch.setenv("PAYMENT_WEBHOOK_SECRET", "whsec_test")
    payload = b'{"type":"payment_succeeded","transaction_reference":"' + tx.reference.encode() + b'"}'
    r = client.post(reverse("payments:webhook"), data=payload, content_type="application/json")
    assert r.status_code == 400
    # correct signature
    sig = hmac.new(b"whsec_test", payload, hashlib.sha256).hexdigest()
    r = client.post(reverse("payments:webhook"), data=payload, content_type="application/json", HTTP_X_SIGNATURE=sig)
    assert r.status_code == 200
    tx.refresh_from_db()
    assert tx.status == PaymentTransaction.Status.SUCCEEDED


@pytest.mark.django_db
def test_webhook_rejected_when_secret_not_configured(monkeypatch, client, client_user):
    tx = services.create_transaction(client_user, Decimal("10"))
    monkeypatch.delenv("PAYMENT_WEBHOOK_SECRET", raising=False)
    payload = b'{"type":"payment_succeeded","transaction_reference":"' + tx.reference.encode() + b'"}'
    r = client.post(reverse("payments:webhook_provider", args=["test"]), data=payload, content_type="application/json")
    assert r.status_code == 503
    tx.refresh_from_db()
    assert tx.status != PaymentTransaction.Status.SUCCEEDED
