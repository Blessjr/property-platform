from django.contrib import admin

from .models import PaymentTransaction, Receipt, Refund


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "amount", "currency", "method", "status", "kind", "provider", "created_at")
    list_filter = ("status", "method", "kind", "currency", "created_at")


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("transaction", "amount", "status", "created_at")
    list_filter = ("status", "created_at")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "transaction", "amount", "currency", "created_at")
