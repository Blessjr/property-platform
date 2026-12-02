from apps.social.forms import SocialLinkForm
from apps.social.services import build_contact_url


def test_whatsapp_link_is_prefilled_with_listing():
    url = build_contact_url("WHATSAPP", "+237 6 55 00 11 22", "Villa Bastos", "https://x.test/listings/1/")
    assert url.startswith("https://wa.me/237655001122?text=")
    assert "Villa%20Bastos" in url


def test_profile_links_from_handle_or_url():
    assert build_contact_url("INSTAGRAM", "@myagency") == "https://instagram.com/myagency"
    assert build_contact_url("TIKTOK", "myagency") == "https://tiktok.com/@myagency"
    assert build_contact_url("FACEBOOK", "https://facebook.com/my.page") == "https://facebook.com/my.page"


def test_phone_and_email():
    assert build_contact_url("PHONE", "+237655001122") == "tel:+237655001122"
    assert build_contact_url("EMAIL", "a@b.com", "Villa").startswith("mailto:a@b.com?subject=")


def test_form_validation():
    assert not SocialLinkForm({"platform": "WHATSAPP", "value": "123"}).is_valid()
    assert SocialLinkForm({"platform": "WHATSAPP", "value": "+237 655 001 122"}).is_valid()
    assert not SocialLinkForm({"platform": "EMAIL", "value": "nope"}).is_valid()
    assert not SocialLinkForm({"platform": "INSTAGRAM", "value": "bad handle!!"}).is_valid()
