import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_about_page_is_available_from_public_navigation(client):
    response = client.get(reverse("about"))

    assert response.status_code == 200
    assert b"About PropertyHub" in response.content
    assert b"Contact us" in response.content


@pytest.mark.django_db
def test_public_home_and_role_browse_paths_are_distinct(client):
    assert client.get("/").status_code == 200
    assert client.get("/client/browse/").status_code == 200
