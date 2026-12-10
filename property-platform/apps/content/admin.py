from django.contrib import admin

from .models import FAQ, Banner, Blog, Page, SEOMetadata


class SEOInline(admin.StackedInline):
    model = SEOMetadata
    extra = 1


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "published", "order")
    list_filter = ("published", "language")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [SEOInline]


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "position", "active", "order")
    list_filter = ("position", "active")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "category", "published", "order")


@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    list_display = ("title", "published", "published_at")
    prepopulated_fields = {"slug": ("title",)}
