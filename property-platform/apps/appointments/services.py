"""Viewing appointments: client requests a slot, owner confirms/declines, either side can cancel."""

from datetime import datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.listings.models import Listing
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Appointment

S = Appointment.Status
MIN_LEAD = timedelta(minutes=30)
MAX_AHEAD = timedelta(days=90)
SLOT = timedelta(minutes=59)  # two confirmed visits of one property may not overlap
MAX_OPEN_PER_LISTING = 3


def request_visit(listing: Listing, client: User, scheduled_for: datetime, note: str = "") -> Appointment:
    now = timezone.now()
    if listing.owner_id == client.pk:
        raise ValidationError("This is your own listing.")
    if not listing.is_published:
        raise ValidationError("This listing is not available.")
    if scheduled_for < now + MIN_LEAD:
        raise ValidationError("Choose a time at least 30 minutes from now.")
    if scheduled_for > now + MAX_AHEAD:
        raise ValidationError("Visits can be booked up to 90 days ahead.")
    open_count = Appointment.objects.filter(listing=listing, client=client, status__in=Appointment.OPEN_STATUSES).count()
    if open_count >= MAX_OPEN_PER_LISTING:
        raise ValidationError("You already have several open visit requests for this property.")

    appointment = Appointment.objects.create(listing=listing, client=client, scheduled_for=scheduled_for, note=note)
    notify(
        listing.owner,
        Notification.Kind.APPOINTMENT,
        f"Visit request: {listing.title}",
        f"{client.get_username()} would like to visit on {timezone.localtime(scheduled_for):%d %b %Y at %H:%M}.",
        url=reverse("appointments:incoming"),
        email=True,
    )
    return appointment


def _has_confirmed_overlap(appointment: Appointment) -> bool:
    return (
        Appointment.objects.filter(
            listing=appointment.listing,
            status=S.CONFIRMED,
            scheduled_for__gt=appointment.scheduled_for - SLOT,
            scheduled_for__lt=appointment.scheduled_for + SLOT,
        )
        .exclude(pk=appointment.pk)
        .exists()
    )


def change(appointment: Appointment, action: str, user: User, owner_note: str = "") -> Appointment:
    """action: confirm | decline | complete | cancel. Enforces who may do what and from which status."""
    is_owner = user.pk == appointment.listing.owner_id or user.is_platform_admin
    is_client = user.pk == appointment.client_id
    if not (is_owner or is_client):
        raise PermissionDenied

    if action == "cancel":
        if appointment.status not in Appointment.OPEN_STATUSES:
            raise ValidationError("This visit can no longer be cancelled.")
        target = S.CANCELLED
    elif action in ("confirm", "decline", "complete"):
        if not is_owner:
            raise PermissionDenied
        if action == "complete":
            if appointment.status != S.CONFIRMED:
                raise ValidationError("Only confirmed visits can be marked as completed.")
            if appointment.scheduled_for > timezone.now():
                raise ValidationError("This visit has not taken place yet.")
            target = S.COMPLETED
        else:
            if appointment.status != S.REQUESTED:
                raise ValidationError("This request has already been answered.")
            if action == "confirm" and _has_confirmed_overlap(appointment):
                raise ValidationError("Another visit is already confirmed at that time.")
            target = S.CONFIRMED if action == "confirm" else S.DECLINED
    else:
        raise ValidationError("Unknown action.")

    appointment.status = target
    if is_owner and owner_note:
        appointment.owner_note = owner_note[:500]
    appointment.save(update_fields=["status", "owner_note", "updated_at"])

    when = f"{timezone.localtime(appointment.scheduled_for):%d %b %Y at %H:%M}"
    title = appointment.listing.title
    if user.pk == appointment.client_id:
        notify(
            appointment.listing.owner,
            Notification.Kind.APPOINTMENT,
            f"Visit cancelled: {title}",
            f"{user.get_username()} cancelled the visit planned for {when}.",
            url=reverse("appointments:incoming"),
        )
    elif target != S.COMPLETED:
        notify(
            appointment.client,
            Notification.Kind.APPOINTMENT,
            f"Visit {target.label.lower()}: {title}",
            f"Your visit on {when} was {target.label.lower()}." + (f" Owner's note: {appointment.owner_note}" if appointment.owner_note else ""),
            url=reverse("appointments:mine"),
            email=True,
        )
    return appointment
