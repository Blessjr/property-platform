from django.urls import path

from . import views

app_name = "inquiries"

urlpatterns = [
    path("send/<int:listing_id>/", views.send_inquiry, name="send"),
    path("mine/", views.mine, name="mine"),
]
