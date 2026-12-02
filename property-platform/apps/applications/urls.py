from django.urls import path

from . import views

app_name = "applications"

urlpatterns = [
    path("", views.mine, name="mine"),
    path("received/", views.incoming, name="incoming"),
    path("apply/<int:listing_id>/", views.apply, name="apply"),
    path("<int:pk>/act/", views.act, name="act"),
]
