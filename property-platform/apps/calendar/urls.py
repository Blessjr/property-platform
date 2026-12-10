from django.urls import path

from . import views

app_name = "calendar"

urlpatterns = [
    path("", views.month, name="month"),
    path("week/", views.week, name="week"),
    path("events/create/", views.event_create, name="event_create"),
    path("events/<int:pk>/export.ics", views.event_ics_download, name="event_ics"),
    path("events/<int:pk>/google.ics", views.event_ics_download, name="event_google_ics"),
    path("events/<int:pk>/add-to-google", views.event_google_calendar_link, name="event_add_to_google"),
    path("events/<int:pk>/sync-google/", views.google_sync_event, name="event_sync_google"),
    path("feed.ics", views.calendar_ics_feed, name="calendar_ics"),
    path("google/connect/", views.google_connect, name="google_connect"),
    path("google/callback/", views.google_callback, name="google_callback"),
    path("events/<int:pk>/delete/", views.event_delete, name="event_delete"),
]
