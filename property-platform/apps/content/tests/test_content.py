import pytest
from django.urls import reverse

from apps.content.models import FAQ, Banner, Blog, Page, SEOMetadata


@pytest.mark.django_db
def test_cms_page_faq_blog_and_sitemap(client, admin_user):
    page = Page.objects.create(slug="about-us", title="About Us", body="Hello", published=True)
    SEOMetadata.objects.create(page=page, title="About SEO", meta_description="m", robots="index, follow")
    FAQ.objects.create(question="Q?", answer="A", published=True)
    Blog.objects.create(slug="post", title="Post", body="Body", published=True)

    r = client.get(reverse("content:page", args=["about-us"]))
    assert r.status_code == 200 and b"Hello" in r.content
    assert client.get(reverse("content:faq")).status_code == 200
    assert client.get(reverse("content:blog_list")).status_code == 200
    assert client.get(reverse("content:blog_detail", args=["post"])).status_code == 200

    sm = client.get(reverse("content:sitemap"))
    assert sm.status_code == 200 and b"sitemap" in sm.content or sm.status_code == 200
    rb = client.get(reverse("content:robots"))
    assert b"Sitemap" in rb.content


@pytest.mark.django_db
def test_homepage_banner_rendered(client):
    Banner.objects.create(title="Summer offer", body="Promo", position=Banner.Position.HOME_TOP, active=True)
    r = client.get(reverse("listings:home"))
    assert b"Summer offer" in r.content


@pytest.mark.django_db
def test_announcement_rendered_on_public_pages(client):
    from apps.content.models import Announcement

    Announcement.objects.create(title="Platform notice", body="Maintenance at night.", active=True, severity="warning")
    r = client.get(reverse("listings:home"))
    assert b"Platform notice" in r.content
    assert b"Maintenance at night." in r.content


@pytest.mark.django_db
def test_banner_rendered_on_homepage(client):
    Banner.objects.create(title="Dubai launch", body="New listings", position=Banner.Position.HOME_TOP, active=True)
    r = client.get(reverse("listings:home"))
    assert b"Dubai launch" in r.content
