from __future__ import annotations

import hashlib
import hmac

from django.conf import settings
from django.contrib.sessions.models import Session
from django.utils import timezone


def _db_sessions():
    engine = getattr(settings, "SESSION_ENGINE", "django.contrib.sessions.backends.db")
    return engine in ("", "django.contrib.sessions.backends.db")


def session_digest(session_key):
    """Non-reversible handle for a session key; rendered instead of the raw key."""
    if not session_key:
        return ""
    secret = (getattr(settings, "SECRET_KEY", "") or "").encode("utf-8")
    return hmac.new(secret, session_key.encode("utf-8"), hashlib.sha256).hexdigest()


def _session_user_id(session):
    try:
        data = session.get_decoded()
    except Exception:  # noqa: BLE001
        return None
    return str(data.get("_auth_user_id", "")) or None


def _owned_sessions(user):
    if not user or not user.is_authenticated or not _db_sessions():
        return []
    user_id = str(user.pk)
    owned = []
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator(chunk_size=100):
        if _session_user_id(session) != user_id:
            continue
        owned.append(session)
    return owned


def active_sessions(user, current_session_key=None):
    """List `user`'s active sessions without rendering raw session keys."""
    sessions = []
    current_session_key = current_session_key or ""
    for session in _owned_sessions(user):
        expires_at = session.expire_date.isoformat()
        current = current_session_key == session.session_key
        sessions.append(
            {
                "session_id": session_digest(session.session_key),
                "current": current,
                "expires_at": expires_at,
            }
        )
    sessions.sort(key=lambda item: (not item["current"], item["expires_at"]))
    return sessions


def revoke_session(user, session_key):
    """Delete `session_key` only if it belongs to `user`. Internal; takes raw key."""
    if not _db_sessions() or not session_key:
        return False
    session = Session.objects.filter(session_key=session_key).first()
    if session is None:
        return False
    if _session_user_id(session) != str(user.pk):
        return False
    session.delete()
    return True


def revoke_session_by_digest(user, session_digest_value):
    """Revoke by rendered non-sensitive digest, checking ownership server-side."""
    if not session_digest_value:
        return False
    wanted = session_digest_value.strip()
    for session in _owned_sessions(user):
        candidate = session_digest(session.session_key)
        if hmac.compare_digest(candidate, wanted):
            session.delete()
            return True
    return False


def revoke_all_except(user, keep_session_key=None):
    """Delete all sessions for `user` except `keep_session_key`. Returns removed count."""
    removed = 0
    keep_session_key = keep_session_key or ""
    for session in _owned_sessions(user):
        if session.session_key == keep_session_key:
            continue
        session.delete()
        removed += 1
    return removed
