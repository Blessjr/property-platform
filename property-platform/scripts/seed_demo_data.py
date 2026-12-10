#!/usr/bin/env python
"""Fill the development database with demo users and Dubai / UAE listings.

Usage:  python scripts/seed_demo_data.py        (safe to re-run; development only)

Demo content is localised for the United Arab Emirates (Dubai), currency AED.
The script resets the password of its four demo accounts each time it runs.
This is development-only and must not be run against production data.
"""

import io
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.core.files import File  # noqa: E402
from django.core.files.base import ContentFile  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from apps.accounts.models import OwnerProfile, User  # noqa: E402
from apps.listings.models import Listing, ListingImage  # noqa: E402
from apps.social.models import SocialLink  # noqa: E402

if not settings.DEBUG:
    sys.exit("Refusing to seed demo data outside development settings.")

PASSWORD = "demo12345!"
CURRENCY = "AED"
COUNTRY = "AE"
COLORS = {"HOUSE": "#1c3f7d", "APARTMENT": "#214f9a", "LAND": "#9c7d24", "CAR": "#ef4444", "COMMERCIAL": "#8b5cf6", "OTHER": "#64748b"}

# title, category, type, price (AED), rent_period, city, address, attributes, latitude, longitude
DEMO: list[tuple[str, str, str, int, str, str, str, dict[str, int | str], float, float]] = [
    (
        "Modern villa in Palm Jumeirah",
        "HOUSE",
        "SALE",
        12_500_000,
        "",
        "Dubai",
        "Palm Jumeirah",
        {"bedrooms": 5, "bathrooms": 5, "area_m2": 420},
        25.1124,
        55.1389,
    ),
    (
        "2-bedroom apartment, Dubai Marina",
        "APARTMENT",
        "RENT",
        95_000,
        "year",
        "Dubai",
        "Dubai Marina",
        {"bedrooms": 2, "bathrooms": 2, "area_m2": 90},
        25.0805,
        55.1403,
    ),
    ("Studio near Burj Khalifa", "APARTMENT", "RENT", 65_000, "year", "Dubai", "Downtown Dubai", {"bedrooms": 1, "area_m2": 45}, 25.1972, 55.2744),
    ("500 m² plot, Dubai South", "LAND", "SALE", 4_500_000, "", "Dubai", "Dubai South", {"area_m2": 500}, 24.8946, 55.1603),
    ("Office space, Business Bay", "COMMERCIAL", "RENT", 250_000, "year", "Dubai", "Business Bay", {"area_m2": 120}, 25.1851, 55.2632),
    (
        "Townhouse in Jumeirah Village Circle",
        "HOUSE",
        "SALE",
        3_800_000,
        "",
        "Dubai",
        "Jumeirah Village Circle",
        {"bedrooms": 3, "bathrooms": 3, "area_m2": 180},
        25.0565,
        55.2120,
    ),
    (
        "3-bedroom apartment, Dubai Creek Harbour",
        "APARTMENT",
        "RENT",
        110_000,
        "year",
        "Dubai",
        "Dubai Creek Harbour",
        {"bedrooms": 3, "bathrooms": 3, "area_m2": 150},
        25.2040,
        55.3435,
    ),
    ("Commercial plot, Al Quoz", "LAND", "SALE", 6_000_000, "", "Dubai", "Al Quoz", {"area_m2": 1000}, 25.1500, 55.2400),
    (
        "1-bedroom, JBR The Walk",
        "APARTMENT",
        "RENT",
        80_000,
        "year",
        "Dubai",
        "JBR",
        {"bedrooms": 1, "bathrooms": 1, "area_m2": 65},
        25.0780,
        55.1330,
    ),
]


DEMO_IMAGES = Path(__file__).resolve().parent / "demo_images"

# Real, royalty-free photos committed in scripts/demo_images/ (see fetch_demo_images.py).
INTERIOR_POOL = ["living_0.jpg", "kitchen_0.jpg", "apartment_0.jpg", "apartment_1.jpg"]


def add_real_images(listing: Listing, title: str) -> None:
    """Insert real photos: a cover + optional interior shots. Falls back to a placeholder."""
    cat = listing.category
    if cat == "HOUSE":
        cover = "villa_0.jpg" if "Palm" in title else "villa_1.jpg"
    elif cat == "APARTMENT":
        cover = (
            "downtown_0.jpg"
            if "Burj Khalifa" in title or "Downtown" in title
            else ("marina_0.jpg" if "Marina" in title or "JBR" in title else ("marina_1.jpg" if "Creek" in title else "apartment_1.jpg"))
        )
    elif cat == "LAND":
        cover = "land_0.jpg" if "plot" in title.lower() else "land_1.jpg"
    elif cat == "COMMERCIAL":
        cover = "commercial_0.jpg"
    else:
        cover = "home_0.jpg"
    images = [cover, *[name for name in INTERIOR_POOL if name != cover][:2]]
    added = False
    for position, name in enumerate(images):
        src = DEMO_IMAGES / name
        if src.exists():
            with src.open("rb") as fh:
                ListingImage.objects.create(
                    listing=listing,
                    image=File(fh, name=name),
                    position=position,
                    alt_text=(f"{title} - {name.split(chr(46))[0].replace(chr(95), chr(32))}" if position else title),
                )
            added = True
    if not added:
        ListingImage.objects.create(listing=listing, image=placeholder(cat, title))


def placeholder(category: str, text: str) -> ContentFile:
    img = Image.new("RGB", (640, 420), COLORS[category])
    draw = ImageDraw.Draw(img)
    draw.text((24, 24), f"{category}\n{text}", fill="white")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)  # pyright: ignore[reportUnknownMemberType]
    return ContentFile(buf.getvalue(), name=f"{category.lower()}.jpg")


def make_user(username: str, role: str, *, is_superuser: bool = False) -> User:
    user: User
    user, _ = User.objects.get_or_create(
        username=username,
        defaults={"email": f"{username}@example.com", "role": role},
    )
    user.email = f"{username}@example.com"
    user.role = role
    user.is_superuser = is_superuser
    user.is_active = True
    user.set_password(PASSWORD)
    user.save(update_fields=["email", "role", "is_superuser", "is_active", "password"])
    return user


superadmin = make_user("admin", User.Role.SUPERADMIN, is_superuser=True)
website_admin = make_user("website_admin", User.Role.WEBSITE_ADMIN)
owner = make_user("owner", User.Role.OWNER)
client_user = make_user("client", User.Role.CLIENT)

profile, _ = OwnerProfile.objects.get_or_create(user=owner, defaults={"display_name": "Dubai Properties", "verified": True})
for platform, value, primary in [
    ("WHATSAPP", "+971 50 123 4567", True),
    ("FACEBOOK", "dubaiproperties", False),
    ("INSTAGRAM", "@dubaiproperties", False),
    ("TIKTOK", "@dubaiproperties", False),
    ("PHONE", "+971 4 123 4567", False),
]:
    SocialLink.objects.get_or_create(owner=profile, platform=platform, defaults={"value": value, "is_primary": primary})

created = 0
for title, cat, typ, price, period, city, addr, attrs, latitude, longitude in DEMO:
    listing, was_created = Listing.objects.get_or_create(
        owner=owner,
        title=title,
        defaults=dict(
            description=f"{title}. Located in {addr}, {city}, Dubai, United Arab Emirates. Contact the owner through the buttons to arrange a visit. Price in AED.",
            category=cat,
            listing_type=typ,
            price=price,
            currency=CURRENCY,
            rent_period=period,
            city=city,
            address=addr,
            region="Dubai",
            country=COUNTRY,
            attributes=attrs,
            status=Listing.Status.PUBLISHED,
            featured=(title.startswith("Modern")),
            latitude=latitude,
            longitude=longitude,
        ),
    )
    if listing.latitude is None or listing.longitude is None:
        listing.latitude = latitude
        listing.longitude = longitude
        listing.save(update_fields=["latitude", "longitude"])
    if was_created:
        add_real_images(listing, title)
        created += 1

Listing.objects.get_or_create(
    owner=owner,
    title="Duplex awaiting approval",
    defaults=dict(
        description="Shows up in the admin moderation queue.",
        category="HOUSE",
        listing_type="SALE",
        price=4_500_000,
        currency=CURRENCY,
        city="Dubai",
        region="Dubai",
        country=COUNTRY,
        status=Listing.Status.PENDING,
    ),
)

# --- demo activity so the client and owner dashboards are not empty ---
from datetime import timedelta  # noqa: E402

from django.utils import timezone  # noqa: E402  # pyright: ignore[reportMissingModuleSource]

from apps.applications import services as application_services  # noqa: E402
from apps.applications.models import Application  # noqa: E402
from apps.appointments import services as appointment_services  # noqa: E402
from apps.appointments.models import Appointment  # noqa: E402
from apps.inquiries.models import ContactMessage, Inquiry  # noqa: E402
from apps.listings.models import Favorite  # noqa: E402
from apps.messaging import services as messaging_services  # noqa: E402
from apps.messaging.models import Conversation, Message  # noqa: E402

apartment = Listing.objects.get(owner=owner, title="2-bedroom apartment, Dubai Marina")
villa = Listing.objects.get(owner=owner, title="Modern villa in Palm Jumeirah")
for item in (apartment, villa):
    Favorite.objects.get_or_create(user=client_user, listing=item)

convo, _ = Conversation.objects.get_or_create(listing=apartment, client=client_user)
if not Message.objects.filter(conversation=convo).exists():
    convo = messaging_services.start_conversation(apartment, client_user, "Hello, is the apartment still available?")
    messaging_services.post_message(convo, owner, "Yes it is! You can visit this week.")
    messaging_services.post_message(convo, client_user, "Great, I'll request a visit.")

visit_note = "Around noon if possible"
if not Appointment.objects.filter(listing=apartment, client=client_user, note=visit_note).exists():
    visit = appointment_services.request_visit(apartment, client_user, timezone.now() + timedelta(days=2, hours=3), "Around noon if possible")
    appointment_services.change(visit, "confirm", owner, "See you at the gate")

if not Appointment.objects.filter(listing=villa, client=client_user, note="").exists():
    appointment_services.request_visit(villa, client_user, timezone.now() + timedelta(days=5), "")

application_message = "Young couple, stable income, long-term stay."
if not Application.objects.filter(
    listing=apartment,
    applicant=client_user,
    status__in=Application.ACTIVE_STATUSES,
).exists():
    application_services.submit(apartment, client_user, application_message, amount=90000, occupants=2)

Inquiry.objects.get_or_create(
    listing=apartment,
    client=client_user,
    message="Could you share more details about the apartment?",
    defaults={
        "name": client_user.get_full_name() or client_user.username,
        "contact": client_user.email,
        "channel": Inquiry.Channel.FORM,
    },
)
ContactMessage.objects.get_or_create(
    user=client_user,
    subject="Demo support request",
    defaults={
        "name": client_user.get_full_name() or client_user.username,
        "email": client_user.email,
        "message": "This sample support request helps test the admin support dashboard.",
    },
)

print(f"Seeded {created} new listings.")
print("Demo accounts (password for all: %s):" % PASSWORD)
print(f"  {client_user.username}       -> Client dashboard")
print(f"  {owner.username}        -> Owner dashboard, listings, inquiries")
print(f"  {website_admin.username} -> Website Admin dashboard")
print(f"  {superadmin.username}       -> Superadmin Django Admin (/django-admin/)")
