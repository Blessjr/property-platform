from django.urls import path

from . import views

app_name = "promotions"

urlpatterns = [
    path("", views.promotion_list, name="list"),
    path("create/", views.promotion_create, name="create"),
    path("<int:pk>/activate/", views.promotion_activate, name="activate"),
    path("<int:pk>/end/", views.promotion_end, name="end"),
]
