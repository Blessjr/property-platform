"""CMS + SEO: pages, banners, FAQs, blog, announcements, SEO metadata."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.core.models import TimeStampedModel


class SEOMetadata(models.Model):
    page = models.OneToOneField("Page", on_delete=models.CASCADE, related_name="seo", null=True, blank=True)
    title = models.CharField(max_length=200, blank=True, verbose_name="SEO title")
    meta_description = models.CharField(max_length=320, blank=True, verbose_name="Meta description")
    keywords = models.CharField(max_length=255, blank=True, verbose_name="Keywords")
    canonical = models.URLField(blank=True)
    og_image = models.URLField(blank=True, verbose_name="Open Graph image")
    robots = models.CharField(max_length=60, blank=True, default="index, follow")
    schema_type = models.CharField(max_length=60, blank=True, default="WebPage")
    schema_json = models.JSONField(default=dict, blank=True, verbose_name="schema.org JSON")

    def __str__(self):
        return self.title or (self.page.title if self.page else "SEO")


class Page(TimeStampedModel):
    slug = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    published = models.BooleanField(default=False)
    show_in_nav = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    language = models.CharField(max_length=5, default="en")

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("content:page", args=[self.slug])


class Banner(TimeStampedModel):
    class Position(models.TextChoices):
        HOME_TOP = "HOME_TOP", "Homepage top"
        HOME = "HOME", "Homepage"
        SIDEBAR = "SIDEBAR", "Sidebar"
        FOOTER = "FOOTER", "Footer"
        LISTING = "LISTING", "Listing"

    title = models.CharField(max_length=200)
    body = models.TextField(blank=True, max_length=500)
    image = models.ImageField(upload_to="banners/", blank=True)
    link_url = models.URLField(blank=True)
    position = models.CharField(max_length=10, choices=Position.choices, default=Position.HOME_TOP)
    active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_active(self):
        from django.utils import timezone

        if not self.active:
            return False
        now = timezone.now()
        if self.starts_at and self.starts_at > now:
            return False
        if self.ends_at and self.ends_at < now:
            return False
        return True


class FAQ(TimeStampedModel):
    question = models.CharField(max_length=300)
    answer = models.TextField()
    category = models.CharField(max_length=120, blank=True)
    published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "question"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class Blog(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120, unique=True)
    body = models.TextField()
    excerpt = models.CharField(max_length=320, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    hero_image = models.ImageField(upload_to="blog/", blank=True)
    tags = models.CharField(max_length=255, blank=True)
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("content:blog_detail", args=[self.slug])


class Announcement(TimeStampedModel):
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True, max_length=1000)
    active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    link_url = models.URLField(blank=True)
    severity = models.CharField(
        max_length=20, default="info", choices=[("info", "Info"), ("success", "Success"), ("warning", "Warning"), ("danger", "Danger")]
    )

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_active(self):
        from django.utils import timezone

        if not self.active:
            return False
        now = timezone.now()
        if self.starts_at and self.starts_at > now:
            return False
        if self.ends_at and self.ends_at < now:
            return False
        return True
