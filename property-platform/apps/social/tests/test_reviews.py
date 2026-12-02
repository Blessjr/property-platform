import pytest
from django.urls import reverse

from apps.social.models import Review


@pytest.mark.django_db
def test_client_can_submit_and_update_one_review_per_category(client, client_user):
    client.force_login(client_user)
    endpoint = reverse("social:client_reviews")
    response = client.post(endpoint, {"category": "WEBSITE", "rating": "5", "body": "Easy to use."})

    assert response.status_code == 302
    review = Review.objects.get(user=client_user, category=Review.Category.WEBSITE)
    assert review.status == Review.Status.PENDING

    client.post(endpoint, {"category": "WEBSITE", "rating": "4", "body": "Updated website feedback."})
    client.post(endpoint, {"category": "SERVICES", "rating": "5", "body": "Helpful service."})

    assert Review.objects.filter(user=client_user).count() == 2
    review.refresh_from_db()
    assert review.body == "Updated website feedback."
    assert review.status == Review.Status.PENDING


@pytest.mark.django_db
def test_website_admin_approves_reviews_and_approved_feedback_is_public(client, client_user, admin_user):
    review = Review.objects.create(
        user=client_user,
        category=Review.Category.SERVICES,
        rating=5,
        body="The viewing was organized well.",
    )
    client.force_login(admin_user)
    assert client.get(reverse("social:owner_reviews")).status_code == 200
    response = client.post(reverse("social:review_status", args=[review.pk]), {"status": "APPROVED"})

    assert response.status_code == 302
    review.refresh_from_db()
    assert review.status == Review.Status.APPROVED
    assert b"The viewing was organized well." in client.get(reverse("listings:home")).content


@pytest.mark.django_db
def test_only_clients_can_submit_reviews_and_only_website_admins_can_moderate(client, client_user, owner):
    client.force_login(owner)
    assert client.get(reverse("social:client_reviews")).status_code == 403
    assert client.get(reverse("social:owner_reviews")).status_code == 403
    client.force_login(client_user)
    assert client.get(reverse("social:owner_reviews")).status_code == 403
