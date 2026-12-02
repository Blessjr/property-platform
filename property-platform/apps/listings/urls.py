from django.urls import path

from . import views

app_name = "listings"

urlpatterns = [
    path("", views.listing_list, name="home"),
    path("browse/", views.listing_list, name="list"),
    path("listings/<int:pk>/", views.listing_detail, name="detail"),
    path("listings/<int:pk>/favorite/", views.toggle_favorite, name="favorite"),
    path("favorites/", views.favorites, name="favorites"),
]
