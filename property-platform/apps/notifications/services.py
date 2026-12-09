from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Notification


def notify(user, kind, title, body="", url="", email=False, dedupe=False):
    """Create an in-app notification (and optionally an email).

    `dedupe=True` skips everything when the user already has an unread notification for the same URL
    (used for chat messages so a busy conversation does not spam the recipient).
    """
    if dedupe and url and Notification.objects.filter(user=user, url=url, read_at__isnull=True).exists():
        return None
    notification = Notification.objects.create(user=user, kind=kind, title=title[:200], body=body, url=url)
    if email and user.email:
        send_mail(
            subject=title,
            message=f"{body}\n\n{url}" if url else body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    return notification


def unread_count(user):
    return Notification.objects.filter(user=user, read_at__isnull=True).count()


def mark_all_read(user):
    return Notification.objects.filter(user=user, read_at__isnull=True).update(read_at=timezone.now())


def notify_new_inquiry(inquiry):
    """Guest inquiry (visitor not logged in): email + in-app alert for the listing owner."""
    owner = inquiry.listing.owner
    notify(
        owner,
        Notification.Kind.MESSAGE,
        f"New inquiry: {inquiry.listing.title}",
        f"{inquiry.name} ({inquiry.contact}): {inquiry.message[:140]}",
        url="/dashboard/inquiries/",
    )
    if not owner.email:
        return False
    body = f"You received a new inquiry about “{inquiry.listing.title}”.\n\nFrom: {inquiry.name}\nContact: {inquiry.contact}\n\n{inquiry.message}\n"
    send_mail(
        subject=f"New inquiry: {inquiry.listing.title}",
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[owner.email],
        fail_silently=True,
    )
    return True


def notify_price_change(listing, old_price):
    """Tell everyone who saved a listing that its price changed."""
    if listing.price == old_price or not listing.is_published:
        return 0
    verb = "dropped" if listing.price < old_price else "changed"
    count = 0
    for favorite in listing.favorites.select_related("user"):
        notify(
            favorite.user,
            Notification.Kind.PRICE,
            f"Price {verb}: {listing.title}",
            f"Now {listing.price:,.0f} {listing.currency} (was {old_price:,.0f}).",
            url=listing.get_absolute_url(),
        )
        count += 1
    return count
