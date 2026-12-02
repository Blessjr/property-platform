import pytest

from apps.accounts.forms import ProfileForm, RegisterForm


@pytest.mark.django_db
def test_phone_is_normalized_using_selected_country(client_user):
    form = ProfileForm(
        data={
            "email": client_user.email,
            "phone": "2025550123",
            "phone_region": "US",
        },
        instance=client_user,
    )

    assert form.is_valid(), form.errors
    assert form.cleaned_data["phone"] == "+12025550123"


@pytest.mark.django_db
def test_invalid_national_phone_is_rejected_for_selected_country(client_user):
    form = ProfileForm(
        data={
            "email": client_user.email,
            "phone": "1234567",
            "phone_region": "US",
        },
        instance=client_user,
    )

    assert not form.is_valid()
    assert "phone" in form.errors


def test_registration_phone_country_can_be_detected_from_browser_locale():
    form = RegisterForm()
    field = form.fields["phone_region"]

    assert field.initial == "AE"
    assert field.widget.attrs["data-phone-country-autodetect"] == "true"
    assert form.fields["phone"].widget.input_type == "tel"
    assert form.fields["phone"].widget.attrs["inputmode"] == "tel"
