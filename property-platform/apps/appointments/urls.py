from django.urls import path

from . import views

app_name = "appointments"

urlpatterns = [
    path("", views.mine, name="mine"),
    path("incoming/", views.incoming, name="incoming"),
    path("request/<int:listing_id>/", views.request_visit, name="request"),
    path("<int:pk>/act/", views.act, name="act"),
]
