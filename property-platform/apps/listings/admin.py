from django.contrib import admin

from .models import Favorite, Listing, ListingImage


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1
    fields = ("image", "position", "alt_text")
    ordering = ("position", "id")


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "listing_type", "status", "city", "price", "owner", "featured")
    list_filter = ("status", "category", "listing_type", "city", "featured")
    search_fields = ("title", "description", "address")
    actions = ["approve", "reject"]
    inlines = [ListingImageInline]

    @admin.action(description="Approve & publish selected")
    def approve(self, request, queryset):
        queryset.update(status=Listing.Status.PUBLISHED)

    @admin.action(description="Reject selected")
    def reject(self, request, queryset):
        queryset.update(status=Listing.Status.REJECTED)


admin.site.register(Favorite)


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ("listing", "image", "position", "alt_text")
    list_filter = ("position",)
    search_fields = ("listing__title", "alt_text")
    raw_id_fields = ("listing",)
