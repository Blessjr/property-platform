from django.urls import path

from . import views

app_name = "disputes"

urlpatterns = [
    path("", views.mine, name="mine"),
    path("create/", views.create, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("manage/", views.AdminDisputeList.as_view(), name="admin_list"),
    path("manage/<int:pk>/act/", views.AdminDisputeAction.as_view(), name="admin_act"),
]
