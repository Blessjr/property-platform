import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from apps.applications import services
from apps.applications.models import Application
from apps.notifications.models import Notification


def test_submit_notifies_owner(client_user, owner, make_listing):
    app = services.submit(make_listing(), client_user, "Family of four, long-term", amount=120000, occupants=4)
    assert app.status == "SUBMITTED" and app.kind_label == "Rental application"
    assert Notification.objects.filter(user=owner, kind="APPLICATION").exists()


def test_sale_listing_is_a_purchase_offer(client_user, make_listing):
    app = services.submit(make_listing(listing_type="SALE"), client_user, "I offer cash", amount=9_000_000)
    assert app.kind_label == "Purchase offer"


def test_no_duplicate_active_application_but_reapply_after_decline(client_user, owner, make_listing):
    listing = make_listing()
    app = services.submit(listing, client_user, "first")
    with pytest.raises(ValidationError):
        services.submit(listing, client_user, "second")
    services.change(app, "decline", owner, "Already rented")
    services.submit(listing, client_user, "second try")  # allowed again
    assert Application.objects.count() == 2


def test_owner_workflow(client_user, owner, make_listing):
    app = services.submit(make_listing(), client_user, "hello")
    services.change(app, "review", owner)
    assert app.status == "UNDER_REVIEW"
    services.change(app, "accept", owner, "Welcome!")
    assert app.status == "ACCEPTED" and app.owner_note == "Welcome!"
    assert Notification.objects.filter(user=client_user, kind="APPLICATION").exists()
    with pytest.raises(ValidationError):
        services.change(app, "decline", owner)  # already decided


def test_applicant_cannot_decide_and_owner_cannot_withdraw(client_user, owner, make_listing):
    app = services.submit(make_listing(), client_user, "hello")
    with pytest.raises(PermissionDenied):
        services.change(app, "accept", client_user)
    with pytest.raises(PermissionDenied):
        services.change(app, "withdraw", owner)
    services.change(app, "withdraw", client_user)
    assert app.status == "WITHDRAWN"


def test_own_and_unpublished_listing_rejected(owner, client_user, make_listing):
    with pytest.raises(ValidationError):
        services.submit(make_listing(), owner, "self")
    with pytest.raises(ValidationError):
        services.submit(make_listing(status="PENDING_REVIEW"), client_user, "hi")


def test_views(client, client_user, owner, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    res = client.post(
        reverse("applications:apply", args=[listing.pk]),
        {"message": "Quiet couple", "amount": "100000", "occupants": "2", "move_in_date": "2027-01-01"},
    )
    assert res.status_code == 302 and Application.objects.count() == 1
    assert "Quiet couple" in client.get(reverse("applications:mine")).content.decode()
    assert client.get(reverse("applications:incoming")).status_code == 403

    client.force_login(owner)
    assert "Quiet couple" in client.get(reverse("applications:incoming")).content.decode()
    client.post(reverse("applications:act", args=[Application.objects.get().pk]), {"action": "accept", "from": "owner"})
    assert Application.objects.get().status == "ACCEPTED"


def test_invalid_amount_rejected(client, client_user, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    client.post(reverse("applications:apply", args=[listing.pk]), {"message": "x", "amount": "-5"})
    assert Application.objects.count() == 0
