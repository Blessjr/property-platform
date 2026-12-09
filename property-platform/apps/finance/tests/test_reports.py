from datetime import date
from decimal import Decimal

import pytest
from django.contrib.admin.models import LogEntry
from django.urls import reverse

from apps.finance.models import FinancialRecord


def create_record(owner, listing, *, amount="100000", commission="5000", expenses="1000"):
    return FinancialRecord.objects.create(
        listing=listing,
        listing_title=listing.title,
        owner=owner,
        transaction_type=listing.listing_type,
        completed_on=date(2026, 11, 1),
        amount=Decimal(amount),
        commission=Decimal(commission),
        expenses=Decimal(expenses),
        currency=listing.currency,
    )


@pytest.mark.django_db
def test_owner_can_record_a_completed_deal_for_an_owned_listing_and_it_is_audited(client, owner, make_listing):
    listing = make_listing(owner=owner, title="Owner's home", currency="XAF")
    client.force_login(owner)

    response = client.post(
        reverse("finance:owner_record_create"),
        {
            "listing": listing.pk,
            "completed_on": "2026-11-01",
            "amount": "12500000",
            "commission": "250000",
            "expenses": "50000",
            "note": "Recorded after closing.",
        },
    )

    record = FinancialRecord.objects.get()
    assert response.status_code == 302
    assert record.owner == owner
    assert record.recorded_by == owner
    assert record.listing_title == listing.title
    assert record.transaction_type == listing.listing_type
    assert record.currency == listing.currency
    assert LogEntry.objects.filter(user=owner, object_id=str(record.pk)).exists()


@pytest.mark.django_db
def test_owner_cannot_record_a_deal_for_another_owners_listing(client, owner, other_owner, make_listing):
    listing = make_listing(owner=other_owner)
    client.force_login(owner)

    response = client.post(
        reverse("finance:owner_record_create"),
        {
            "listing": listing.pk,
            "completed_on": "2026-11-01",
            "amount": "100000",
            "commission": "5000",
            "expenses": "0",
        },
    )

    assert response.status_code == 200
    assert "Select a valid choice" in response.content.decode()
    assert FinancialRecord.objects.count() == 0


@pytest.mark.django_db
def test_owner_report_is_scoped_to_owner_and_groups_by_currency(client, owner, other_owner, make_listing):
    own_listing = make_listing(owner=owner, title="My apartment", currency="XAF")
    other_listing = make_listing(owner=other_owner, title="Other owner's home", currency="USD")
    create_record(owner, own_listing)
    create_record(other_owner, other_listing, amount="300")
    client.force_login(owner)

    response = client.get(reverse("finance:owner_report"))

    assert response.status_code == 200
    assert b"My apartment" in response.content
    assert b"Other owner's home" not in response.content
    assert len(response.context["financial_summary"]) == 1
    assert response.context["financial_summary"][0]["amount_total"] == Decimal("100000")


@pytest.mark.django_db
def test_only_owners_can_use_owner_finance_pages(client, client_user, admin_user):
    for user in (client_user, admin_user):
        client.force_login(user)
        assert client.get(reverse("finance:owner_report")).status_code == 403
        assert client.get(reverse("finance:owner_record_create")).status_code == 403


@pytest.mark.django_db
def test_workspace_routes_render_finance_links_with_their_role_prefix(client, owner, admin_user):
    owner_login = client.post(
        "/owner/accounts/login/",
        {
            "username": owner.username,
            "password": "pass12345!",
        },
    )
    assert owner_login.status_code == 302
    owner_dashboard = client.get("/owner/dashboard/owner/")
    assert owner_dashboard.status_code == 200
    assert b'href="/owner/finance/owner/"' in owner_dashboard.content
    assert client.get("/owner/finance/owner/").status_code == 200

    admin_login = client.post(
        "/admin/accounts/login/",
        {
            "username": admin_user.username,
            "password": "pass12345!",
        },
    )
    assert admin_login.status_code == 302
    admin_dashboard = client.get("/admin/dashboard/admin/")
    assert admin_dashboard.status_code == 200
    assert b'href="/admin/dashboard/admin/financial/"' in admin_dashboard.content
    assert client.get("/admin/dashboard/admin/financial/").status_code == 200


@pytest.mark.django_db
def test_website_admin_gets_aggregate_only_and_superadmin_gets_global_details(client, admin_user, platform_owner, owner, other_owner, make_listing):
    first_listing = make_listing(owner=owner, title="Confidential owner property")
    second_listing = make_listing(owner=other_owner, title="Second owner property", currency="USD")
    create_record(owner, first_listing, amount="100000", commission="5000", expenses="1000")
    create_record(other_owner, second_listing, amount="300", commission="30", expenses="5")

    client.force_login(admin_user)
    admin_response = client.get(reverse("dashboard:financial_reports"))
    assert admin_response.status_code == 200
    assert len(admin_response.context["financial_summary"]) == 2
    assert "financial_records" not in admin_response.context
    assert b"Confidential owner property" not in admin_response.content
    assert b"Commission recorded" not in admin_response.content
    assert b"Total recorded deal amount" in admin_response.content

    client.force_login(platform_owner)
    superadmin_response = client.get(reverse("dashboard:financial_reports"))
    assert superadmin_response.status_code == 200
    assert len(superadmin_response.context["financial_records"]) == 2
    assert b"Confidential owner property" in superadmin_response.content
    assert b"Commission" in superadmin_response.content


@pytest.mark.django_db
def test_clients_cannot_access_platform_financial_reports(client, client_user):
    client.force_login(client_user)

    assert client.get(reverse("dashboard:financial_reports")).status_code == 403
