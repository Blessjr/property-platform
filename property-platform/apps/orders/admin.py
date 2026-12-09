from django.contrib import admin

from .models import Order, OrderItem, Payment, ReturnRequest, StockMovement


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


class ReturnInline(admin.TabularInline):
    model = ReturnRequest
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "client", "seller", "total", "currency", "status", "payment_status", "delivery_status", "created_at")
    list_filter = ("status", "payment_status", "delivery_status", "currency", "created_at")
    search_fields = ("reference", "client__username", "client__email", "delivery_address")
    inlines = [OrderItemInline, PaymentInline, ReturnInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "amount", "currency", "method", "status", "transaction_reference", "created_at")
    list_filter = ("status", "method", "currency", "created_at")


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ("order", "order_item", "quantity", "status", "refund_amount", "created_at")
    list_filter = ("status", "created_at")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("listing", "delta", "reason", "note", "created_at")
    list_filter = ("reason", "created_at")
    raw_id_fields = ("listing", "created_by")
