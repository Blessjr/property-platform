import re

import pytest
from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.test import Client as DjangoClient


def _csrf_token(response):
    match = re.search(rb'name="csrfmiddlewaretoken" value="([^"]+)"', response.content)
    assert match
    return match.group(1).decode()


@pytest.mark.django_db
def test_role_sessions_are_independent_on_one_host(client, client_user, owner, admin_user):
    client_response = client.post(
        "/client/accounts/login/",
        {
            "username": client_user.username,
            "password": "pass12345!",
        },
        HTTP_HOST="127.0.0.1:8000",
    )
    owner_response = client.post(
        "/owner/accounts/login/",
        {
            "username": owner.username,
            "password": "pass12345!",
        },
        HTTP_HOST="127.0.0.1:8000",
    )
    admin_response = client.post(
        "/admin/accounts/login/",
        {
            "username": admin_user.username,
            "password": "pass12345!",
        },
        HTTP_HOST="127.0.0.1:8000",
    )

    client_cookie = client_response.cookies[f"{settings.SESSION_COOKIE_NAME}_client"]
    owner_cookie = owner_response.cookies[f"{settings.SESSION_COOKIE_NAME}_owner"]
    admin_cookie = admin_response.cookies[f"{settings.SESSION_COOKIE_NAME}_admin"]
    assert client_cookie["domain"] == owner_cookie["domain"] == admin_cookie["domain"] == ""
    assert len({client_cookie.value, owner_cookie.value, admin_cookie.value}) == 3
    assert LogEntry.objects.filter(
        user=client_user,
        object_id=str(client_user.pk),
        change_message__contains="Signed in through the client workspace.",
    ).exists()
    assert LogEntry.objects.filter(
        user=owner,
        object_id=str(owner.pk),
        change_message__contains="Signed in through the owner workspace.",
    ).exists()
    client_dashboard = client.get("/client/dashboard/me/")
    owner_dashboard = client.get("/owner/dashboard/owner/")
    admin_dashboard = client.get("/admin/dashboard/admin/")
    assert client_dashboard.status_code == owner_dashboard.status_code == admin_dashboard.status_code == 200
    assert b'href="/client/accounts/profile/"' in client_dashboard.content
    assert b"Owner workspace" in owner_dashboard.content
    assert b'href="/admin/dashboard/users/"' in admin_dashboard.content


@pytest.mark.django_db
def test_role_csrf_tokens_remain_valid_after_signing_into_other_workspaces(client_user, owner, admin_user):
    browser = DjangoClient(enforce_csrf_checks=True)

    client_login = browser.get("/client/accounts/login/")
    client_login_response = browser.post(
        "/client/accounts/login/",
        {
            "username": client_user.username,
            "password": "pass12345!",
            "csrfmiddlewaretoken": _csrf_token(client_login),
        },
    )
    assert client_login_response.status_code == 302
    client_dashboard = browser.get("/client/dashboard/me/")
    client_token = _csrf_token(client_dashboard)

    owner_login = browser.get("/owner/accounts/login/")
    owner_login_response = browser.post(
        "/owner/accounts/login/",
        {
            "username": owner.username,
            "password": "pass12345!",
            "csrfmiddlewaretoken": _csrf_token(owner_login),
        },
    )
    assert owner_login_response.status_code == 302
    owner_dashboard = browser.get("/owner/dashboard/owner/")
    owner_token = _csrf_token(owner_dashboard)

    admin_login = browser.get("/admin/accounts/login/")
    admin_login_response = browser.post(
        "/admin/accounts/login/",
        {
            "username": admin_user.username,
            "password": "pass12345!",
            "csrfmiddlewaretoken": _csrf_token(admin_login),
        },
    )
    assert admin_login_response.status_code == 302

    client_logout = browser.post(
        "/client/accounts/logout/",
        {"csrfmiddlewaretoken": client_token},
    )
    owner_logout = browser.post(
        "/owner/accounts/logout/",
        {"csrfmiddlewaretoken": owner_token},
    )

    assert client_logout.status_code == owner_logout.status_code == 302
    assert browser.get("/admin/dashboard/admin/").status_code == 200
    assert browser.get("/owner/dashboard/owner/").status_code == 302
    assert browser.get("/client/dashboard/me/").status_code == 302


@pytest.mark.django_db
def test_logging_out_client_keeps_owner_session(client, client_user, owner):
    client.post("/client/accounts/login/", {"username": client_user.username, "password": "pass12345!"})
    client.post("/owner/accounts/login/", {"username": owner.username, "password": "pass12345!"})

    client.post("/client/accounts/logout/")

    assert client.get("/owner/dashboard/owner/").status_code == 200
    assert client.get("/client/dashboard/me/").status_code == 302


@pytest.mark.django_db
def test_workspace_login_rejects_wrong_role(client, client_user):
    response = client.post(
        "/owner/accounts/login/",
        {
            "username": client_user.username,
            "password": "pass12345!",
        },
    )

    assert response.status_code == 200
    assert b"cannot sign in through the owner workspace" in response.content


def test_workspace_shortcuts_open_distinct_workspaces(client):
    assert client.get("/client").headers["Location"] == "/client/"
    assert client.get("/owner").headers["Location"] == "/owner/"
    assert client.get("/admin/").headers["Location"] == "/admin/accounts/login/"


def test_legacy_localhost_role_hosts_redirect_to_path_workspaces(client):
    client_home = client.get("/", HTTP_HOST="client.localhost:8000")
    owner_login = client.get("/accounts/login/", HTTP_HOST="owner.localhost:8000")

    assert client_home.status_code == 302
    assert client_home.headers["Location"] == "/client/"
    assert owner_login.status_code == 302
    assert owner_login.headers["Location"] == "/owner/accounts/login/"


@pytest.mark.django_db
def test_legacy_role_suffix_login_url_redirects_to_canonical_login(client):
    response = client.get(
        "/client/accounts/login/client?next=%2Fclient%2F",
        HTTP_HOST="client.localhost:8000",
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/client/accounts/login/?next=%2Fclient%2F"
    assert client.get(response.headers["Location"], HTTP_HOST="client.localhost:8000").status_code == 200


@pytest.mark.django_db
def test_owner_workspace_does_not_offer_public_registration(client):
    client_form = client.get("/client/accounts/register/").content

    assert b"role" not in client_form.lower()
    assert client.get("/owner/accounts/register/").headers["Location"] == "/owner/accounts/login/"
    assert client.get("/admin/accounts/register/").headers["Location"] == "/admin/accounts/login/"


@pytest.mark.django_db
def test_only_superusers_can_open_django_admin(client, owner, admin_user, platform_owner):
    client.force_login(owner)
    assert client.get("/django-admin/").status_code == 403
    client.force_login(admin_user)
    assert client.get("/django-admin/").status_code == 403
    client.force_login(platform_owner)
    admin_response = client.get("/django-admin/")
    assert admin_response.status_code == 200
    assert b"Superadmin" in admin_response.content
    assert b"admin-theme.css" in admin_response.content


@pytest.mark.django_db
def test_only_superadmins_can_manage_roles_and_system_configuration_in_django_admin(client, admin_user, platform_owner):
    user_admin_url = "/django-admin/accounts/user/"
    client.force_login(admin_user)
    assert client.get(user_admin_url).status_code == 403

    client.force_login(platform_owner)
    response = client.get(user_admin_url)
    assert response.status_code == 200
    add_user_response = client.get("/django-admin/accounts/user/add/")
    assert add_user_response.status_code == 200
    assert b'name="role"' in add_user_response.content
    change_user_response = client.get(f"/django-admin/accounts/user/{admin_user.pk}/change/")
    assert change_user_response.status_code == 200
    assert b'name="is_superuser"' in change_user_response.content


@pytest.mark.django_db
def test_superadmin_does_not_sign_in_through_role_workspace(client, platform_owner):
    response = client.post(
        "/owner/accounts/login/",
        {
            "username": platform_owner.username,
            "password": "pass12345!",
        },
    )
    assert response.status_code == 200
    assert b"cannot sign in through the owner workspace" in response.content
