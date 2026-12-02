from django.urls import path

from . import views

app_name = "social"

urlpatterns = [
    path("", views.client_reviews, name="client_reviews"),
    path("manage/", views.OwnerReviewList.as_view(), name="owner_reviews"),
    path("manage/<int:pk>/status/", views.ReviewStatusView.as_view(), name="review_status"),
    path("give/", views.AdminReviewCreateView.as_view(), name="admin_review_create"),
]
