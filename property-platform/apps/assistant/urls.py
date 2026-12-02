from django.urls import path

from . import views

app_name = "assistant"

urlpatterns = [
    path("search/", views.ai_search, name="search"),
    path("describe/", views.ai_describe, name="describe"),
]
