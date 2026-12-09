from django.urls import path

from . import views

app_name = "calendar"

urlpatterns = [
    path("", views.month, name="month"),
    path("week/", views.week, name="week"),
    path("events/create/", views.event_create, name="event_create"),
    path("events/<int:pk>/delete/", views.event_delete, name="event_delete"),
]
