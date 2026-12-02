from django.urls import reverse

from apps.listings.models import Favorite
from apps.notifications.models import Notification
from apps.notifications.services import mark_all_read, notify, notify_price_change, unread_count


def test_notify_and_counts(client_user):
    notify(client_user, "MESSAGE", "Hello", "body", url="/x/")
    assert unread_count(client_user) == 1
    mark_all_read(client_user)
    assert unread_count(client_user) == 0


def test_open_marks_read_and_redirects_internal_only(client, client_user):
    n = notify(client_user, "MESSAGE", "Hi", url="/messages/")
    evil = notify(client_user, "MESSAGE", "Evil", url="https://evil.example/")
    client.force_login(client_user)
    res = client.get(reverse("notifications:open", args=[n.pk]))
    assert res["Location"] == "/messages/"
    n.refresh_from_db()
    assert n.is_read
    assert client.get(reverse("notifications:open", args=[evil.pk]))["Location"] == reverse("notifications:list")


def test_cannot_open_someone_elses_notification(client, client_user, owner):
    n = notify(owner, "MESSAGE", "Private")
    client.force_login(client_user)
    assert client.get(reverse("notifications:open", args=[n.pk])).status_code == 404


def test_list_and_read_all(client, client_user):
    notify(client_user, "LISTING", "Approved")
    client.force_login(client_user)
    assert "Approved" in client.get(reverse("notifications:list")).content.decode()
    client.post(reverse("notifications:read_all"))
    assert unread_count(client_user) == 0


def test_navbar_badges_show_unread(client, client_user):
    notify(client_user, "MESSAGE", "One")
    client.force_login(client_user)
    html = client.get(reverse("listings:list")).content.decode()
    assert 'aria-label="Notifications"' in html and ">1<" in html.replace(" ", "").replace("\n", "")


def test_price_drop_notifies_savers(client_user, make_listing):
    listing = make_listing(price=200000)
    Favorite.objects.create(user=client_user, listing=listing)
    old = listing.price
    listing.price = 150000
    listing.save()
    assert notify_price_change(listing, old) == 1
    note = Notification.objects.get(user=client_user)
    assert note.kind == "PRICE" and "dropped" in note.title


def test_unpublished_listing_does_not_notify(client_user, make_listing):
    listing = make_listing(price=200000, status="PENDING_REVIEW")
    Favorite.objects.create(user=client_user, listing=listing)
    assert notify_price_change(listing, 300000) == 0
