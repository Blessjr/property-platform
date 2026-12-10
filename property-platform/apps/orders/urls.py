from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.mine, name="mine"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:listing_id>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:listing_id>/", views.cart_remove, name="cart_remove"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("checkout/", views.checkout, name="checkout"),
    path("incoming/", views.incoming, name="incoming"),
    path("inventory/", views.inventory, name="inventory"),
    path("inventory/movements/", views.inventory_movements, name="inventory_movements"),
    path("inventory/export.csv", views.inventory_export_csv, name="inventory_export"),
    path("inventory/import/", views.inventory_import_csv, name="inventory_import"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/act/", views.act, name="act"),
    path("items/<int:pk>/return/", views.return_request, name="return_request"),
    path("returns/<int:pk>/decide/", views.return_decision, name="return_decision"),
]
