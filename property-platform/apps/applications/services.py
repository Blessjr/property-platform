from datetime import date
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from apps.accounts.models import User
from apps.listings.models import Listing
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Application

S = Application.Status


def submit(
    listing: Listing,
    applicant: User,
    message: str,
    amount: Decimal | int | None = None,
    move_in_date: date | None = None,
    occupants: int | None = None,
) -> Application:
    if listing.owner_id == applicant.pk:
        raise ValidationError("This is your own listing.")
    if not listing.is_published:
        raise ValidationError("This listing is not available.")
    if Application.objects.filter(listing=listing, applicant=applicant, status__in=Application.ACTIVE_STATUSES).exists():
        raise ValidationError("You already have an active application for this property.")
    application = Application.objects.create(
        listing=listing, applicant=applicant, message=message, amount=amount, move_in_date=move_in_date, occupants=occupants
    )
    notify(
        listing.owner,
        Notification.Kind.APPLICATION,
        f"{application.kind_label}: {listing.title}",
        f"From {applicant.get_username()}.",
        url=reverse("applications:incoming"),
        email=True,
    )
    return application


def change(application: Application, action: str, user: User, owner_note: str = "") -> Application:
    """Applicant: withdraw. PropertyHub owner: review | accept | decline."""
    is_owner = user.pk == application.listing.owner_id or user.is_platform_admin
    is_applicant = user.pk == application.applicant_id
    if not (is_owner or is_applicant):
        raise PermissionDenied

    if action == "withdraw":
        if not is_applicant:
            raise PermissionDenied
        if application.status not in (S.SUBMITTED, S.REVIEW):
            raise ValidationError("This application can no longer be withdrawn.")
        target = S.WITHDRAWN
    elif action in ("review", "accept", "decline"):
        if not is_owner:
            raise PermissionDenied
        allowed = {"review": (S.SUBMITTED,), "accept": (S.SUBMITTED, S.REVIEW), "decline": (S.SUBMITTED, S.REVIEW)}[action]
        if application.status not in allowed:
            raise ValidationError("This application cannot be changed from its current status.")
        target = {"review": S.REVIEW, "accept": S.ACCEPTED, "decline": S.DECLINED}[action]
    else:
        raise ValidationError("Unknown action.")

    application.status = target
    if is_owner and owner_note:
        application.owner_note = owner_note[:500]
    application.save(update_fields=["status", "owner_note", "updated_at"])

    if is_applicant:
        notify(
            application.listing.owner,
            Notification.Kind.APPLICATION,
            f"Application withdrawn: {application.listing.title}",
            f"{user.get_username()} withdrew their application.",
            url=reverse("applications:incoming"),
        )
    else:
        notify(
            application.applicant,
            Notification.Kind.APPLICATION,
            f"{application.kind_label} {target.label.lower()}: {application.listing.title}",
            application.owner_note,
            url=reverse("applications:mine"),
            email=True,
        )
    return application
