import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.session_tools import (
    active_sessions,
    revoke_all_except,
    revoke_session,
    revoke_session_by_digest,
    session_digest,
)


def _user(username="session_user", **kw):
    data = {"username": username, "email": f"{username}@example.com"}
    data.update(kw)
    return User.objects.create_user(**data)


def _session_for(user, session_key=None):
    store = SessionStore(session_key)
    store["_auth_user_id"] = str(user.pk)
    store["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
    store.create()
    return store.session_key


@pytest.mark.django_db
def test_active_sessions_lists_only_user_sessions_without_raw_keys():
    user = _user()
    other = _user("other_session_user")
    current = _session_for(user)
    extra = _session_for(user)
    _session_for(other)
    expired_key = _session_for(user)
    expired_session = Session.objects.get(session_key=expired_key)
    from datetime import timedelta

    from django.utils import timezone

    expired_session.expire_date = timezone.now() - timedelta(seconds=1)
    expired_session.save(update_fields=["expire_date"])

    sessions = active_sessions(user, current_session_key=current)
    assert len(sessions) == 2
    rendered = repr(sessions)
    assert current not in rendered
    assert extra not in rendered
    assert expired_key not in rendered
    assert session_digest(current) in rendered
    by_digest = {s["session_id"]: s for s in sessions}
    assert by_digest[session_digest(current)]["current"] is True
    assert by_digest[session_digest(extra)]["current"] is False
    assert session_digest(current) != current


@pytest.mark.django_db
def test_revoke_session_only_revokes_owned_session():
    user = _user()
    other = _user("other_session_user")
    key = _session_for(user)
    other_key = _session_for(other)

    assert revoke_session(user, other_key) is False
    assert Session.objects.filter(session_key=other_key).exists()
    assert revoke_session(user, key) is True
    assert not Session.objects.filter(session_key=key).exists()


@pytest.mark.django_db
def test_revoke_session_by_digest_checks_ownership():
    user = _user()
    other = _user("other_session_user")
    key = _session_for(user)
    other_key = _session_for(other)

    assert revoke_session_by_digest(user, session_digest(other_key)) is False
    assert Session.objects.filter(session_key=other_key).exists()
    assert revoke_session_by_digest(user, session_digest(key)) is True
    assert not Session.objects.filter(session_key=key).exists()
    assert revoke_session_by_digest(user, "not-a-digest") is False


@pytest.mark.django_db
def test_revoke_all_except_keeps_current_and_removes_others():
    user = _user()
    other = _user("other_session_user")
    keep = _session_for(user)
    remove_a = _session_for(user)
    remove_b = _session_for(user)
    other_key = _session_for(other)

    removed = revoke_all_except(user, keep_session_key=keep)
    assert removed == 2
    assert Session.objects.filter(session_key=keep).exists()
    assert not Session.objects.filter(session_key=remove_a).exists()
    assert not Session.objects.filter(session_key=remove_b).exists()
    assert Session.objects.filter(session_key=other_key).exists()


@pytest.mark.django_db
def test_active_sessions_view_renders_no_raw_session_keys_and_can_revoke(client):
    user = _user()
    user.set_password("S3cret!Passw0rd")
    user.save(update_fields=["password"])
    client.force_login(user)
    session = client.session
    session.save()
    current_key = session.session_key
    extra_key = _session_for(user)

    r = client.get(reverse("accounts:active_sessions"))
    assert r.status_code == 200
    body = r.content.decode("utf-8")
    assert current_key not in body
    assert extra_key not in body
    assert session_digest(extra_key) in body
    assert "session_key" not in body
    assert "_key" not in body

    r = client.post(reverse("accounts:revoke_session"), {"session_id": session_digest(extra_key)})
    assert r.status_code == 302
    assert not Session.objects.filter(session_key=extra_key).exists()
    assert Session.objects.filter(session_key=current_key).exists()


@pytest.mark.django_db
def test_revoke_other_sessions_keeps_current(client):
    user = _user()
    client.force_login(user)
    session = client.session
    session.save()
    current_key = session.session_key
    extra = _session_for(user)

    r = client.post(reverse("accounts:revoke_other_sessions"))
    assert r.status_code == 302
    assert Session.objects.filter(session_key=current_key).exists()
    assert not Session.objects.filter(session_key=extra).exists()
