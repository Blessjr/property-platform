from django.urls import path

from . import views

app_name = "team"

urlpatterns = [
    path("", views.team_list, name="list"),
    path("invite/", views.team_invite, name="invite"),
    path("<int:pk>/role/", views.team_assign_role, name="assign_role"),
    path("<int:pk>/disable/", views.team_disable, name="disable"),
    path("<int:pk>/permission/", views.team_permission, name="permission"),
]
