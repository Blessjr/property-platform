from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .models import Order, OrderItem, ReturnRequest


def _error(exc):
    return "; ".join(exc.messages) if hasattr(exc, "messages") else (str(exc) or "You are not allowed to do that.")


# ------------------------------- cart + checkout -------------------------------
def cart(request):
    return render(request, "orders/cart.html", {"cart": services.cart_detail(request), "page_title": "Cart"})


@require_POST
def cart_add(request, listing_id):
    try:
        services.cart_add(request, listing_id, request.POST.get("quantity", 1))
        messages.success(request, "Added to cart.")
    except ValidationError as exc:
        messages.error(request, _error(exc))
    return redirect("orders:cart")


@require_POST
def cart_remove(request, listing_id):
    services.cart_remove(request, listing_id)
    return redirect("orders:cart")


@require_POST
def cart_clear(request):
    services.cart_clear(request)
    return redirect("orders:cart")


@login_required
def checkout(request):
    if request.method == "POST":
        try:
            order = services.checkout(
                request,
                delivery_address=request.POST.get("delivery_address", ""),
                delivery_city=request.POST.get("delivery_city", "Dubai"),
                delivery_country=request.POST.get("delivery_country", "AE"),
                notes=request.POST.get("notes", ""),
            )
            messages.success(request, f"Order {order.reference} placed.")
            return redirect("orders:detail", pk=order.pk)
        except (ValidationError, PermissionDenied) as exc:
            messages.error(request, _error(exc))
    return render(request, "orders/checkout.html", {"cart": services.cart_detail(request), "page_title": "Checkout"})


# ------------------------------- order pages -------------------------------
@login_required
def mine(request):
    orders = Order.objects.filter(Q(client=request.user) | Q(seller=request.user)).distinct().prefetch_related("items").order_by("-created_at")
    return render(request, "orders/mine.html", {"orders": orders, "page_title": "My orders"})


@login_required
def incoming(request):
    if not request.user.can_publish:
        raise PermissionDenied
    qs = Order.objects.prefetch_related("items").order_by("-created_at")
    if not request.user.is_platform_admin:
        qs = qs.filter(seller=request.user)
    return render(request, "orders/incoming.html", {"orders": qs, "page_title": "Incoming orders"})


@login_required
def detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items", "payments", "returns"), pk=pk)
    if not services.can_view_order(request.user, order):
        raise PermissionDenied
    return render(
        request, "orders/detail.html", {"order": order, "page_title": order.reference, "can_manage": services.can_manage_order(request.user, order)}
    )


@login_required
@require_POST
def act(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        services.advance(order, request.POST.get("action", ""), request.user, request.POST.get("note", ""))
        messages.success(request, "Order updated.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, _error(exc))
    return redirect("orders:detail", pk=pk)


@login_required
@require_POST
def return_request(request, pk):
    order_item = get_object_or_404(OrderItem, pk=pk)
    try:
        services.request_return(request.user, order_item, request.POST.get("reason", ""), request.POST.get("quantity", 1))
        messages.success(request, "Return requested.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, _error(exc))
    return redirect("orders:detail", pk=order_item.order_id)


@login_required
@require_POST
def return_decision(request, pk):
    ret = get_object_or_404(ReturnRequest, pk=pk)
    try:
        services.decide_return(request.user, ret, request.POST.get("decision", ""))
        messages.success(request, "Return updated.")
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, _error(exc))
    return redirect("orders:detail", pk=ret.order_id)


@login_required
def inventory(request):
    if not request.user.can_publish:
        raise PermissionDenied
    rows = services.inventory_report(request.user)
    return render(request, "orders/inventory.html", {"rows": rows, "page_title": "Inventory"})


@login_required
def inventory_movements(request):
    if not request.user.can_publish:
        raise PermissionDenied
    from .models import StockMovement

    movements = StockMovement.objects.select_related("listing").order_by("-created_at")[:100]
    if not request.user.is_platform_admin:
        movements = movements.filter(listing__owner=request.user)
    return render(request, "orders/inventory_movements.html", {"movements": movements, "page_title": "Stock movements"})


@login_required
def inventory_export_csv(request):
    from django.http import HttpResponse

    if not request.user.can_publish:
        raise PermissionDenied
    csv_text = services.inventory_csv(request.user)
    response = HttpResponse(csv_text, content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="inventory.csv"'
    return response


@login_required
@require_POST
def inventory_import_csv(request):
    if not request.user.can_publish:
        raise PermissionDenied
    upload = request.FILES.get("file") or request.FILES.get("csv")
    if upload:
        result = services.import_inventory_csv(request.user, upload)
        messages.success(request, f"Inventory import: {result}")
    else:
        messages.error(request, "Choose a CSV file.")
    return redirect("orders:inventory")
