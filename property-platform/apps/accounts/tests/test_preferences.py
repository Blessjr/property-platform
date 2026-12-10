import pytest

from apps.accounts.forms import ProfileForm
from apps.accounts.models import User


@pytest.mark.django_db
def test_profile_form_includes_language_and_currency_preferences():
    user = User.objects.create_user(username="prefs", email="prefs@example.com")
    user.preferred_language = "ar"
    user.preferred_currency = "USD"
    user.save()

    form = ProfileForm(instance=user)
    assert form["preferred_language"].value() == "ar"
    assert form["preferred_currency"].value() == "USD"
    rendered = form.as_p()
    assert "United Arab Emirates Dirham" in rendered
    assert "Arabic" in rendered or "العربية" in rendered
