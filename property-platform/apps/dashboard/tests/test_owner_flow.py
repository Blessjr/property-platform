from django.contrib.admin.models import LogEntry
from django.urls import reverse

from apps.listings.models import Listing


def payload(**over):
    data = {
        "title": "Nice flat",
        "description": "A bright two bedroom flat close to the market.",
        "category": "APARTMENT",
        "listing_type": "RENT",
        "price": "150000",
        "currency": "XAF",
        "rent_period": "month",
        "address": "Rue 1",
        "city": "Yaoundé",
        "region": "Centre",
        "country": "CM",
        "bedrooms": "2",
        "action": "publish",
    }
    data.update(over)
    return data


def test_owner_publishes_listing_immediately(client, owner, client_user, png_file):
    client.force_login(owner)
    res = client.post(reverse("dashboard:owner_listing_create"), payload(images=[png_file("a.png"), png_file("b.png")]))
    assert res.status_code == 302
    listing = Listing.objects.get(title="Nice flat")
    assert listing.owner == owner
    assert listing.status == Listing.Status.PUBLISHED
    assert Listing.objects.published().filter(pk=listing.pk).exists()
    assert LogEntry.objects.filter(
        user=owner,
        object_id=str(listing.pk),
        change_message__contains="Published listing directly from the owner workspace.",
    ).exists()
    assert listing.attributes == {"bedrooms": 2}
    assert listing.images.count() == 2
    client.force_login(client_user)
    public_detail = client.get(listing.get_absolute_url())
    assert public_detail.status_code == 200 and b"Nice flat" in public_detail.content


def test_website_admin_can_publish_listing_for_a_selected_owner(client, admin_user, owner):
    client.force_login(admin_user)
    response = client.post(
        reverse("dashboard:owner_listing_create"),
        payload(owner=owner.pk),
    )

    assert response.status_code == 302
    listing = Listing.objects.get(title="Nice flat")
    assert listing.owner == owner
    assert listing.status == Listing.Status.PUBLISHED


def test_save_draft(client, owner):
    client.force_login(owner)
    client.post(reverse("dashboard:owner_listing_create"), payload(action="draft"))
    assert Listing.objects.get().status == Listing.Status.DRAFT


def test_non_image_upload_rejected(client, owner):
    from django.core.files.uploadedfile import SimpleUploadedFile

    client.force_login(owner)
    fake = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
    res = client.post(reverse("dashboard:owner_listing_create"), payload(images=[fake]))
    assert res.status_code == 200 and not Listing.objects.exists()


def test_owners_are_scoped_but_website_admins_can_manage_platform_listings(client, owner, other_owner, admin_user, make_listing):
    listing = make_listing()
    client.force_login(other_owner)
    assert client.get(reverse("dashboard:owner_listing_edit", args=[listing.pk])).status_code == 404
    client.force_login(admin_user)
    assert client.get(reverse("dashboard:owner_listing_edit", args=[listing.pk])).status_code == 200


def test_owner_admin_can_edit_published_listing(client, owner, make_listing):
    listing = make_listing(status="PUBLISHED")
    client.force_login(owner)
    res = client.post(reverse("dashboard:owner_listing_edit", args=[listing.pk]), payload(title="Changed", action="draft"))
    assert res.status_code == 302
    listing.refresh_from_db()
    assert listing.title == "Changed" and listing.status == "PUBLISHED"


def test_admin_moderation_flow(client, admin_user, make_listing):
    listing = make_listing(status="PENDING_REVIEW")
    client.force_login(admin_user)
    client.post(reverse("dashboard:listing_status", args=[listing.pk]), {"action": "approve", "next": "/dashboard/moderation/"})
    listing.refresh_from_db()
    assert listing.status == "PUBLISHED"


def test_owner_can_approve_via_post(client, owner, make_listing):
    listing = make_listing(status="PENDING_REVIEW")
    client.force_login(owner)
    client.post(reverse("dashboard:listing_status", args=[listing.pk]), {"action": "approve"})
    listing.refresh_from_db()
    assert listing.status == "PUBLISHED"


def test_social_links_crud(client, owner):
    from apps.social.models import SocialLink

    client.force_login(owner)
    client.post(reverse("dashboard:owner_social"), {"platform": "WHATSAPP", "value": "+237 655 001 122", "is_primary": "on"})
    client.post(reverse("dashboard:owner_social"), {"platform": "WHATSAPP", "value": "+237 677 000 111"})  # update
    assert SocialLink.objects.count() == 1 and SocialLink.objects.get().value == "+237 677 000 111"
    link = SocialLink.objects.get()
    client.post(reverse("dashboard:owner_social_delete", args=[link.pk]))
    assert SocialLink.objects.count() == 0


def test_social_link_delete_is_owner_scoped(client, owner, other_owner):
    from apps.social.models import SocialLink

    link = SocialLink.objects.create(owner=other_owner.owner_profile, platform="PHONE", value="+237655001122")
    client.force_login(owner)
    assert client.post(reverse("dashboard:owner_social_delete", args=[link.pk])).status_code == 404
