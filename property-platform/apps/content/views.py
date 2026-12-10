from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import FAQ, Blog, Page


def page(request, slug):
    obj = get_object_or_404(Page, slug=slug, published=True)
    seo = getattr(obj, "seo", None)
    return render(request, "content/page.html", {"page_obj": obj, "seo": seo, "page_title": obj.title})


def faq(request):
    faqs = FAQ.objects.filter(published=True)
    return render(request, "content/faq.html", {"faqs": faqs, "page_title": "Frequently asked questions"})


def blog_list(request):
    posts = Blog.objects.filter(published=True)
    return render(request, "content/blog_list.html", {"posts": posts, "page_title": "Blog"})


def blog_detail(request, slug):
    post = get_object_or_404(Blog, slug=slug, published=True)
    return render(request, "content/blog_detail.html", {"post": post, "page_title": post.title})


def sitemap_xml(request):
    """Minimal XML sitemap for CMS pages + listings + blog + core pages."""
    from django.utils import timezone

    from apps.listings.models import Listing

    site = request.build_absolute_uri("/").rstrip("/")
    urls = [
        f"{site}{path}"
        for path in ("/", "/browse/", "/about/", "/contact/", "/terms/", "/privacy/", "/accessibility/", "/rera-disclaimer/", "/faq/", "/blog/")
    ]
    urls += [site + p.get_absolute_url() for p in Page.objects.filter(published=True)]
    urls += [site + b.get_absolute_url() for b in Blog.objects.filter(published=True)]
    urls += [site + l.get_absolute_url() for l in Listing.objects.published().iterator()]
    lastmod = timezone.now().date().isoformat()
    items = "\n".join(f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod></url>" for u in urls)
    body = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>'
    return HttpResponse(body, content_type="application/xml")


def robots_txt(request):
    site = request.build_absolute_uri("/").rstrip("/")
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /dashboard/",
        "Disallow: /admin/",
        "Disallow: /django-admin/",
        "Disallow: /owner/",
        "Disallow: /client/",
        f"Sitemap: {site}/sitemap.xml",
    ]
    body = "\n".join(lines) + "\n"
    return HttpResponse(body, content_type="text/plain")
