from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time


def generate_secret(length=20):
    return base64.b32encode(secrets.token_bytes(length)).decode("utf-8").rstrip("=")


def _pad(secret):
    return secret + "=" * (-len(secret) % 8)


def hotp(secret, counter, digits=6, digest=hashlib.sha1):
    key = base64.b32decode(_pad(secret.upper()), casefold=True)
    msg = struct.pack(">Q", counter)
    hs = hmac.new(key, msg, digest).digest()
    offset = hs[-1] & 0x0F
    code = struct.unpack(">I", hs[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10**digits)).zfill(digits)


def totp(secret, timestamp=None, interval=30, digits=6, drift=0, digest=hashlib.sha1):
    if timestamp is None:
        timestamp = time.time()
    counter = int(timestamp // interval) + drift
    return hotp(secret, counter, digits=digits, digest=digest)


def verify_totp(secret, code, *, window=1, interval=30, digits=6, timestamp=None):
    code = (code or "").strip().replace(" ", "")
    if not code:
        return False
    if timestamp is None:
        timestamp = time.time()
    for drift in range(-window, window + 1):
        if hmac.compare_digest(totp(secret, timestamp, interval=interval, digits=digits, drift=drift), code):
            return True
    return False


def provisioning_uri(secret, account_name, issuer="PropertyHub"):
    label = f"{issuer}:{account_name}"
    params = f"secret={secret}&issuer={issuer}&algorithm=SHA1&digits=6&period=30"
    from urllib import parse

    return "otpauth://totp/" + parse.quote(label) + "?" + params


def generate_backup_codes(n=8):
    return [secrets.token_hex(4) for _ in range(n)]


def hash_backup_code(code):
    """Hash a normalized backup code for at-rest storage."""
    normalized = (code or "").strip().lower().replace("-", "")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def verify_backup_code(stored_codes, code):
    """Return remaining codes if `code` matches one; else None. Accepts hashed or legacy plain codes."""
    normalized = (code or "").strip().lower().replace("-", "")
    digest = hash_backup_code(normalized)
    for i, stored in enumerate(stored_codes or []):
        candidate = (stored or "").strip().lower()
        if hmac.compare_digest(candidate, normalized) or hmac.compare_digest(candidate, digest):
            return list(stored_codes[:i]) + list(stored_codes[i + 1 :])
    return None
