import pytest
from django.urls import reverse

from apps.accounts.models import TwoFactorSecret, User
from apps.accounts.two_factor import (
    generate_backup_codes,
    generate_secret,
    hash_backup_code,
    hotp,
    provisioning_uri,
    totp,
    verify_backup_code,
    verify_totp,
)


# RFC 4226 test vectors.
def test_hotp_rfc4226_vectors():
    secret = b"12345678901234567890"
    import base64

    encoded = base64.b32encode(secret).decode().rstrip("=")
    expected = ["755224", "287082", "359152", "969429", "338314", "254676", "287922", "162583", "399871", "520489"]
    assert [hotp(encoded, i) for i in range(10)] == expected


def test_totp_time_steps_and_window():
    secret = generate_secret()
    timestamp = 1_700_000_000
    code = totp(secret, timestamp=timestamp)
    assert verify_totp(secret, code, timestamp=timestamp, window=1)
    assert verify_totp(secret, totp(secret, timestamp=timestamp - 30), timestamp=timestamp, window=1)
    assert not verify_totp(secret, totp(secret, timestamp=timestamp - 90), timestamp=timestamp, window=1)
    assert not verify_totp(secret, "000000", timestamp=timestamp, window=1) or code == "000000"
    assert not verify_totp(secret, "", timestamp=timestamp)


def test_provisioning_uri():
    uri = provisioning_uri("SECRET", "user@example.com", issuer="PropertyHub")
    assert uri.startswith("otpauth://totp/PropertyHub%3Auser%40example.com?")
    assert "secret=SECRET" in uri
    assert "issuer=PropertyHub" in uri


def test_backup_codes_single_use_removal():
    codes = generate_backup_codes(4)
    assert len(codes) == 4
    remaining = verify_backup_code(codes, codes[1])
    assert remaining == codes[:1] + codes[2:]
    assert verify_backup_code(codes, "wrong") is None
    assert verify_backup_code(remaining, codes[1]) is None


def test_backup_codes_hashed_at_rest_and_single_use():
    codes = generate_backup_codes(4)
    stored = [hash_backup_code(code) for code in codes]
    assert codes[0] not in stored
    remaining = verify_backup_code(stored, codes[1])
    assert remaining == stored[:1] + stored[2:]
    assert verify_backup_code(remaining, codes[1]) is None


@pytest.mark.django_db
def test_login_with_two_factor_totp_and_backup_code(client):
    user = User.objects.create_user(username="twofa", email="twofa@example.com", password="S3cret!Passw0rd", role=User.Role.CLIENT)
    secret = generate_secret()
    backup_codes = generate_backup_codes(4)
    TwoFactorSecret.objects.create(user=user, secret=secret, enabled=True, confirmed=True, backup_codes=list(backup_codes))

    r = client.post(reverse("accounts:login"), {"username": "twofa", "password": "S3cret!Passw0rd"})
    assert r.status_code == 200
    session = client.session
    assert session.get("two_factor_user_id") == user.pk
    assert not session.get("_auth_user_id")

    r = client.post(reverse("accounts:two_factor_verify"), {"code": "bad"})
    assert r.status_code == 200
    # pending state retained on invalid code
    assert client.session.get("two_factor_user_id") == user.pk

    client2_backup = backup_codes[0]
    r = client.post(reverse("accounts:two_factor_verify"), {"code": client2_backup})
    assert r.status_code == 302
    session = client.session
    assert session.get("_auth_user_id") == str(user.pk)
    assert not session.get("two_factor_user_id")
    tf = TwoFactorSecret.objects.get(user=user)
    assert client2_backup not in tf.backup_codes


@pytest.mark.django_db
def test_two_factor_setup_confirm_disable(client):
    user = User.objects.create_user(username="twofa_setup", email="twofa_setup@example.com", password="S3cret!Passw0rd")
    client.force_login(user)

    r = client.get(reverse("accounts:two_factor_setup"))
    assert r.status_code == 200
    tf = TwoFactorSecret.objects.get(user=user)
    assert tf.secret
    assert not tf.enabled

    r = client.post(reverse("accounts:two_factor_setup"), {"action": "confirm", "code": totp(tf.secret)})
    assert r.status_code == 200
    tf.refresh_from_db()
    assert tf.enabled and tf.confirmed
    assert tf.backup_codes
    body = r.content.decode("utf-8")
    assert "Save these" in body or "backup codes" in body.lower()

    r = client.post(reverse("accounts:two_factor_setup"), {"action": "disable"})
    tf.refresh_from_db()
    assert not tf.enabled and tf.backup_codes == []


@pytest.mark.django_db
def test_remember_me_extends_session_without_two_factor(client):
    user = User.objects.create_user(username="remember_me", email="remember_me@example.com", password="S3cret!Passw0rd")
    r = client.post(
        reverse("accounts:login"),
        {"username": user.username, "password": "S3cret!Passw0rd", "remember": "on"},
    )
    assert r.status_code == 302
    session = client.session
    assert session.get_expiry_age() > 29 * 24 * 60 * 60


@pytest.mark.django_db
def test_accounts_without_two_factor_login_normally(client):
    user = User.objects.create_user(username="no2fa", email="no2fa@example.com", password="S3cret!Passw0rd")
    r = client.post(reverse("accounts:login"), {"username": "no2fa", "password": "S3cret!Passw0rd"})
    assert r.status_code == 302
    assert client.session.get("_auth_user_id") == str(user.pk)
    assert not client.session.get("two_factor_user_id")


def _create_two_factor_user(username):
    user = User.objects.create_user(username=username, email=f"{username}@example.com", password="S3cret!Passw0rd")
    secret = generate_secret()
    TwoFactorSecret.objects.create(user=user, secret=secret, enabled=True, confirmed=True, backup_codes=[])
    return user, secret


@pytest.mark.django_db
def test_two_factor_preserves_safe_next_and_remember(client):
    user, secret = _create_two_factor_user("twofa_next_safe")
    safe_next = "/client/dashboard/me/"
    r = client.post(
        reverse("accounts:login") + "?next=" + safe_next,
        {"username": user.username, "password": "S3cret!Passw0rd", "remember": "on"},
    )
    assert r.status_code == 200
    assert client.session.get("two_factor_next") == safe_next
    assert client.session.get("two_factor_remember") is True

    r = client.post(reverse("accounts:two_factor_verify"), {"code": totp(secret)})
    assert r.status_code == 302
    assert r["Location"] == safe_next
    session = client.session
    assert session.get_expiry_age() > 29 * 24 * 60 * 60
    assert not session.get("two_factor_next")
    assert not session.get("two_factor_remember")


@pytest.mark.django_db
def test_two_factor_rejects_unsafe_next(client):
    user, secret = _create_two_factor_user("twofa_next_unsafe")
    r = client.post(
        reverse("accounts:login") + "?next=https://evil.example/steal",
        {"username": user.username, "password": "S3cret!Passw0rd"},
    )
    assert r.status_code == 200
    r = client.post(reverse("accounts:two_factor_verify"), {"code": totp(secret)})
    assert r.status_code == 302
    assert r["Location"] == reverse("dashboard:index")
    assert "evil.example" not in r["Location"]


@pytest.mark.django_db
def test_two_factor_invalid_code_keeps_safe_next_and_remember_pending(client):
    user, secret = _create_two_factor_user("twofa_next_invalid")
    safe_next = "/dashboard/me/"
    client.post(
        reverse("accounts:login") + "?next=" + safe_next,
        {"username": user.username, "password": "S3cret!Passw0rd", "remember": "on"},
    )
    r = client.post(reverse("accounts:two_factor_verify"), {"code": "not-a-code"})
    assert r.status_code == 200
    session = client.session
    assert session.get("two_factor_next") == safe_next
    assert session.get("two_factor_remember") is True

    r = client.post(reverse("accounts:two_factor_verify"), {"code": totp(secret)})
    assert r.status_code == 302
    assert r["Location"] == safe_next
