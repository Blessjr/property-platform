from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("", views.payments_list, name="list"),
    path("order/<int:pk>/pay/", views.order_checkout_payment, name="order_pay"),
    path("webhook/", views.webhook, name="webhook"),
    path("webhook/<str:provider>/", views.webhook, name="webhook_provider"),
]
