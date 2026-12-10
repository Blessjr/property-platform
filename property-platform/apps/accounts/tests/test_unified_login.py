from pathlib import Path

import pytest
from django.urls import reverse

from apps.accounts.models import User

PASSWORD = "S3cret!Passw0rd"

REQUIRED_NAV_ITEMS = [
    "Home",
    "Browse Properties",
    "Cars",
    "Land",
    "Spare Parts",
    "Map Search",
    "About Us",
    "Contact Us",
]

REMOVED_ROLE_LOGINS = [
    "Owner sign in",
    "Owner Sign In",
    "Website Admin sign in",
    "Website Admin Sign In",
    "Other role-specific login buttons",
]


@pytest.mark.django_db
def test_navbar_has_complete_professional_primary_navigation(client):
    r = client.get(reverse("listings:home"))
    assert r.status_code == 200
    html = r.content.decode("utf-8")
    nav_start = html.index('id="nav-menu"')
    nav_end = html.index("</nav>", nav_start)
    navbar = html[nav_start:nav_end]

    for item in REQUIRED_NAV_ITEMS:
        assert item in navbar
    for obsolete in REMOVED_ROLE_LOGINS:
        assert obsolete not in html
    assert "Create client account" not in html

    assert "DUBAI · UAE" in html
    assert "Sign In" in html
    assert html.count("Sign In") == 1
    assert "Create Account" in navbar
    assert navbar.count("Create Account") == 1
    assert 'href="/accounts/login/"' in navbar
    assert 'href="/client/accounts/register/"' in navbar
    assert 'href="/owner/accounts/login/"' not in navbar
    assert 'href="/admin/accounts/login/"' not in navbar
    assert 'href="/client/accounts/login/"' not in navbar
    assert 'name="language"' in navbar
    assert 'id="nav-toggle"' in html
    assert 'aria-controls="nav-menu"' in html
    assert 'aria-expanded="false"' in html
    styles = Path("static/src/input.css").read_text(encoding="utf-8")
    assert "white-space: nowrap;" in styles
    assert "overflow-wrap: normal;" in styles
    assert "word-break: normal;" in styles
    assert 'value="OWNER"' not in navbar
    assert 'value="WEBSITE_ADMIN"' not in navbar
    assert 'value="SUPERADMIN"' not in navbar
    assert 'name="role"' not in navbar


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("path", "active_label"),
    [
        ("/", "Home"),
        ("/browse/", "Browse Properties"),
        ("/browse/?category=CAR", "Cars"),
        ("/browse/?category=LAND", "Land"),
        ("/browse/?category=CAR_SPARE_PARTS", "Spare Parts"),
        ("/about/", "About Us"),
        ("/contact/", "Contact Us"),
    ],
)
def test_active_page_indicators(client, path, active_label):
    r = client.get(path)
    assert r.status_code == 200
    html = r.content.decode("utf-8")
    assert f'aria-current="page">{active_label}</a>' in html or f'aria-current="page"> {active_label}</a>' in html


@pytest.mark.django_db
def test_unified_login_page_has_no_role_selector_and_offers_client_registration(client):
    r = client.get("/accounts/login/")
    assert r.status_code == 200
    html = r.content.decode("utf-8")
    assert 'name="username"' in html
    assert 'name="password"' in html
    assert 'name="role"' not in html
    assert 'name="dashboard"' not in html
    assert "Owner sign in" not in html
    assert "Website Admin sign in" not in html
    assert 'href="/client/accounts/register/"' in html
    assert "Create Account" in html


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "expected"),
    [
        (User.Role.CLIENT, reverse("dashboard:client_home")),
        (User.Role.OWNER, reverse("dashboard:owner_home")),
        (User.Role.WEBSITE_ADMIN, reverse("dashboard:admin_home")),
    ],
)
def test_unified_login_redirects_role_to_existing_dashboard(client, role, expected):
    username = f"unified_{role.lower()}"
    user = User.objects.create_user(username=username, email=f"{username}@example.com", password=PASSWORD, role=role)
    r = client.post("/accounts/login/", {"username": user.username, "password": PASSWORD})
    assert r.status_code == 302
    assert r["Location"] == reverse("dashboard:index"), f"POST Location={r['Location']!r}"
    dashboard = client.get(r["Location"])
    assert dashboard["Location"] == expected, f"Dashboard Location={dashboard['Location']!r}; POST={r['Location']!r}"


@pytest.mark.django_db
def test_unified_login_redirects_superadmin_without_manual_dashboard_selection(client):
    user = User.objects.create_superuser(username="unified_superadmin", email="super@example.com", password=PASSWORD)
    r = client.post("/accounts/login/", {"username": user.username, "password": PASSWORD})
    assert r.status_code == 302
    assert r["Location"] == reverse("dashboard:index")
    assert client.get(r["Location"])["Location"] == reverse("admin:index")


@pytest.mark.django_db
def test_unified_login_rejects_invalid_credentials_and_preserves_role_checks(client, owner):
    r = client.post("/accounts/login/", {"username": owner.username, "password": "wrong-password"})
    assert r.status_code == 200
    assert not r.wsgi_request.user.is_authenticated
    html = r.content.decode("utf-8")
    assert "Please enter a correct username and password" in html or "Check your credentials" in html or "correct" in html.lower()
    assert 'name="role"' not in html
