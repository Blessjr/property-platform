from django.urls import path

from . import views

app_name = "content"

urlpatterns = [
    path("pages/<slug:slug>/", views.page, name="page"),
    path("faq/", views.faq, name="faq"),
    path("blog/", views.blog_list, name="blog_list"),
    path("blog/<slug:slug>/", views.blog_detail, name="blog_detail"),
    path("sitemap.xml", views.sitemap_xml, name="sitemap"),
    path("robots.txt", views.robots_txt, name="robots"),
]
