"""Client <-> owner conversations (this replaces the old one-way "enquiry" for logged-in users)."""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, OuterRef, Q, Subquery
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.listings.models import Listing
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Conversation, Message

MAX_BODY = 2000
MAX_PER_HOUR = 30


def conversations_for(user):
    """Conversations the user takes part in, newest first, with unread count and last message preview."""
    last = Message.objects.filter(conversation=OuterRef("pk")).order_by("-created_at", "-id")
    return (
        Conversation.objects.filter(Q(client=user) | Q(listing__owner=user))
        .select_related("listing", "client", "listing__owner__owner_profile")
        .annotate(
            unread=Count("messages", filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=user)),
            last_body=Subquery(last.values("body")[:1]),
            last_at=Subquery(last.values("created_at")[:1]),
        )
        .order_by("-updated_at")
    )


def unread_messages_count(user):
    return (
        Message.objects.filter(read_at__isnull=True)
        .exclude(sender=user)
        .filter(Q(conversation__client=user) | Q(conversation__listing__owner=user))
        .count()
    )


def mark_read(conversation, user):
    conversation.messages.filter(read_at__isnull=True).exclude(sender=user).update(read_at=timezone.now())


def post_message(conversation: Conversation, sender: User, body: str) -> Message:
    body = (body or "").strip()
    if not conversation.is_participant(sender):
        raise PermissionDenied
    if not body:
        raise ValidationError("Write a message first.")
    if len(body) > MAX_BODY:
        raise ValidationError(f"Messages are limited to {MAX_BODY} characters.")
    recent = Message.objects.filter(sender=sender, created_at__gte=timezone.now() - timedelta(hours=1)).count()
    if recent >= MAX_PER_HOUR:
        raise ValidationError("You are sending messages too quickly. Please try again later.")

    message = Message.objects.create(conversation=conversation, sender=sender, body=body)
    Conversation.objects.filter(pk=conversation.pk).update(updated_at=timezone.now())
    notify(
        conversation.other_party(sender),
        Notification.Kind.MESSAGE,
        f"New message about {conversation.listing.title}",
        body[:140],
        url=reverse("messaging:thread", args=[conversation.pk]),
        email=True,
        dedupe=True,
    )
    return message


def start_conversation(listing: Listing, client: User, body: str) -> Conversation:
    """Create (or reuse) the thread for this listing and send the first message. Returns the conversation."""
    if listing.owner_id == client.pk:
        raise ValidationError("This is your own listing.")
    if not listing.is_published:
        raise ValidationError("This listing is not available.")
    conversation, _ = Conversation.objects.get_or_create(listing=listing, client=client)
    post_message(conversation, client, body)
    return conversation
