import pytest
from django.core import mail
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from apps.messaging import services
from apps.messaging.models import Conversation, Message
from apps.notifications.models import Notification


def test_client_starts_conversation_and_owner_is_notified(client, client_user, owner, make_listing):
    listing = make_listing()
    client.force_login(client_user)
    res = client.post(reverse("messaging:start", args=[listing.pk]), {"body": "Is it still available?"})
    convo = Conversation.objects.get()
    assert res.status_code == 302 and res["Location"] == reverse("messaging:thread", args=[convo.pk])
    assert convo.client == client_user and convo.owner == owner
    assert Notification.objects.filter(user=owner, kind="MESSAGE").count() == 1
    assert any("Is it still available?" in m.body for m in mail.outbox)


def test_reply_flow_and_unread_counts(client, client_user, owner, make_listing):
    listing = make_listing()
    convo = services.start_conversation(listing, client_user, "Hello")
    assert services.unread_messages_count(owner) == 1 and services.unread_messages_count(client_user) == 0

    client.force_login(owner)
    assert "Hello" in client.get(reverse("messaging:thread", args=[convo.pk])).content.decode()  # opening marks as read
    assert services.unread_messages_count(owner) == 0
    client.post(reverse("messaging:thread", args=[convo.pk]), {"body": "Yes, come and visit"})
    assert services.unread_messages_count(client_user) == 1
    assert Message.objects.count() == 2


def test_repeated_messages_do_not_spam_notifications(client_user, owner, make_listing):
    convo = services.start_conversation(make_listing(), client_user, "one")
    services.post_message(convo, client_user, "two")
    services.post_message(convo, client_user, "three")
    assert Notification.objects.filter(user=owner).count() == 1  # one unread alert per conversation


def test_third_party_cannot_read_or_write(client, make_user, client_user, make_listing):
    convo = services.start_conversation(make_listing(), client_user, "private")
    stranger = make_user("stranger")
    client.force_login(stranger)
    assert client.get(reverse("messaging:thread", args=[convo.pk])).status_code == 404
    with pytest.raises(PermissionDenied):
        services.post_message(convo, stranger, "hi")


def test_admin_cannot_read_private_threads(client, admin_user, client_user, make_listing):
    convo = services.start_conversation(make_listing(), client_user, "private")
    client.force_login(admin_user)
    assert client.get(reverse("messaging:thread", args=[convo.pk])).status_code == 404


def test_validation_rules(owner, client_user, make_listing):
    listing = make_listing()
    with pytest.raises(ValidationError):
        services.start_conversation(listing, owner, "talking to myself")
    with pytest.raises(ValidationError):
        services.start_conversation(make_listing(status="DRAFT"), client_user, "hi")
    convo = services.start_conversation(listing, client_user, "ok")
    with pytest.raises(ValidationError):
        services.post_message(convo, client_user, "   ")
    with pytest.raises(ValidationError):
        services.post_message(convo, client_user, "x" * 2001)


def test_throttle(client_user, make_listing):
    convo = services.start_conversation(make_listing(), client_user, "m0")
    for i in range(services.MAX_PER_HOUR - 1):
        services.post_message(convo, client_user, f"m{i + 1}")
    with pytest.raises(ValidationError):
        services.post_message(convo, client_user, "one too many")


def test_inbox_lists_conversations_for_both_sides(client, client_user, owner, make_listing):
    services.start_conversation(make_listing(title="Villa Rosa"), client_user, "hello")
    for user in (client_user, owner):
        client.force_login(user)
        html = client.get(reverse("messaging:inbox")).content.decode()
        assert "Villa Rosa" in html and "hello" in html


def test_anonymous_must_log_in(client):
    assert client.get(reverse("messaging:inbox")).status_code == 302
