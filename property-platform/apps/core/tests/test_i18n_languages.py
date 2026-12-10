import pytest
from django.utils import translation

from apps.core.templatetags.formatting import money


@pytest.mark.django_db
def test_languages_registered():
    codes = {code for code, _name in __import__("django.conf", fromlist=["settings"]).settings.LANGUAGES}
    assert {"en", "ar", "fr"}.issubset(codes)


@pytest.mark.django_db
@pytest.mark.parametrize("lang", ["en", "ar", "fr"])
def test_home_renders_each_language(client, lang):
    translation.activate(lang)
    r = client.get("/", HTTP_ACCEPT_LANGUAGE=lang)
    assert r.status_code == 200
    body = r.content.decode("utf-8")
    assert f'lang="{lang}' in body
    if lang == "ar":
        assert 'dir="rtl"' in body
    else:
        assert 'dir="ltr"' in body


def test_money_formatting_unaffected_by_language():
    translation.activate("ar")
    assert "AED" in money(1000, "AED")
