"""Order, checkout, inventory, delivery, return + payment workflows for `CAR_SPARE_PARTS`."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.listings.models import Listing

from .models import Order, OrderItem, Payment, ReturnRequest, StockMovement

CART_SESSION_KEY = "propertyhub_cart"

ORDERABLE_CATEGORIES = (Listing.Category.CAR_SPARE_PARTS, Listing.Category.CAR, Listing.Category.SUV, Listing.Category.MOTORCYCLE)


# ------------------------------- cart (session) -------------------------------
def cart_items(request) -> list[dict]:
    return list(request.session.get(CART_SESSION_KEY, []))


def _save_cart(request, items):
    request.session[CART_SESSION_KEY] = items
    request.session.modified = True


def cart_add(request, listing_pk, quantity=1):
    listing = Listing.objects.published().filter(pk=listing_pk).first()
    if listing is None:
        raise ValidationError("That product is not available.")
    if listing.category == Listing.Category.CAR_SPARE_PARTS and listing.owner_id == request.user.pk:
        raise ValidationError("You can't buy your own listing.")
    try:
        quantity = max(1, int(quantity))
    except (TypeError, ValueError) as exc:
        raise ValidationError("Choose a valid quantity.") from exc
    items = cart_items(request)
    for item in items:
        if item.get("listing_id") == listing.pk:
            item["quantity"] = int(item.get("quantity", 1)) + quantity
            _save_cart(request, items)
            return
    items.append({"listing_id": listing.pk, "quantity": quantity})
    _save_cart(request, items)


def cart_remove(request, listing_pk):
    items = [i for i in cart_items(request) if i.get("listing_id") != int(listing_pk)]
    _save_cart(request, items)


def cart_clear(request):
    _save_cart(request, [])


def cart_detail(request):
    """Resolve session cart into line dicts (skip missing listings)."""
    lines = []
    for item in cart_items(request):
        listing = Listing.objects.published().filter(pk=item.get("listing_id")).first()
        if listing is None:
            continue
        quantity = max(1, int(item.get("quantity", 1)))
        unit = listing.price or Decimal("0")
        lines.append(
            {
                "listing": listing,
                "quantity": quantity,
                "unit_price": unit,
                "line_total": unit * quantity,
                "currency": listing.currency or "AED",
            }
        )
    subtotal = sum((l["line_total"] for l in lines), Decimal("0"))
    return {"lines": lines, "subtotal": subtotal, "count": len(lines)}


# ------------------------------- stock reservations -------------------------------
def _stock_int(listing) -> int | None:
    attrs = listing.attributes or {}
    if attrs.get("stock") in (None, ""):
        return None
    try:
        return int(attrs.get("stock", 0))
    except (TypeError, ValueError):
        return None


def expire_reservations():
    from .models import StockReservation

    now = timezone.now()
    return StockReservation.objects.filter(status=StockReservation.Status.ACTIVE, expires_at__lt=now).update(status=StockReservation.Status.EXPIRED)


def reserved_quantity(listing, exclude=None):
    from django.db.models import Sum

    from .models import StockReservation

    expire_reservations()
    qs = StockReservation.objects.filter(listing=listing, status=StockReservation.Status.ACTIVE)
    if exclude is not None:
        qs = qs.exclude(pk=exclude)
    return int(qs.aggregate(n=Sum("quantity"))["n"] or 0)


def available_stock(listing):
    stock = _stock_int(listing)
    if stock is None:
        return None
    return max(0, stock - reserved_quantity(listing))


def reserve_stock(user, listing, quantity=1, minutes=30):
    from .models import StockReservation

    try:
        quantity = max(1, int(quantity))
    except (TypeError, ValueError) as exc:
        raise ValidationError("Choose a valid quantity.") from exc
    stock = _stock_int(listing)
    if stock is not None:
        free = available_stock(listing)
        if free is not None and quantity > free:
            raise ValidationError(f"Only {free} in stock.")
    return StockReservation.objects.create(
        listing=listing,
        user=user if user and user.is_authenticated else None,
        quantity=quantity,
        expires_at=timezone.now() + timezone.timedelta(minutes=minutes),
        status=StockReservation.Status.ACTIVE,
    )


def release_reservation(reservation):
    from .models import StockReservation

    if reservation.status == StockReservation.Status.ACTIVE:
        reservation.status = StockReservation.Status.RELEASED
        reservation.save(update_fields=["status", "updated_at"])
    return reservation


def convert_reservation(reservation, order=None):
    from .models import StockReservation

    reservation.status = StockReservation.Status.CONVERTED
    reservation.order = order
    reservation.save(update_fields=["status", "order", "updated_at"])
    return reservation


# ------------------------------- checkout -------------------------------
@transaction.atomic
def checkout(request, *, delivery_address="", delivery_city="Dubai", delivery_country="AE", notes="", shipping=Decimal("0")):
    """Create an order from the session cart. Reduce `stock` where tracked + ledger it."""
    user = request.user
    if not user.is_authenticated:
        raise PermissionDenied("Sign in to check out.")
    detail = cart_detail(request)
    lines = detail["lines"]
    if not lines:
        raise ValidationError("Your cart is empty.")

    listing0 = lines[0]["listing"]
    seller = listing0.owner
    currency = listing0.currency or "AED"

    order = Order.objects.create(
        client=user,
        seller=seller,
        currency=currency,
        shipping=shipping or Decimal("0"),
        delivery_address=delivery_address[:255],
        delivery_city=delivery_city[:100] or "Dubai",
        delivery_country=(delivery_country or "AE")[:2],
        notes=(notes or "")[:500],
        recorded_by=user,
    )
    for line in lines:
        listing = line["listing"]
        OrderItem.objects.create(
            order=order,
            listing=listing,
            title_snapshot=listing.title[:200],
            unit_price=line["unit_price"],
            quantity=line["quantity"],
            currency=listing.currency or currency,
        )
        _reduce_stock(listing, line["quantity"], user, order)
    order.recompute_totals(save=False)
    # Apply the best matching active discount promotion (recorded `order.promotion_code`).
    try:
        from apps.promotions.services import discount_amount

        order.discount = discount_amount(order.subtotal + order.shipping, listing0, user)
        if order.discount:
            order.promotion_code = order.promotion_code or "ACTIVE_DISCOUNT"
    except Exception:  # noqa: BLE001
        order.discount = order.discount or Decimal("0")
    order.recompute_totals()
    cart_clear(request)
    return order


def _reduce_stock(listing, quantity, user, order):
    """Decrement `attributes.stock` when a numeric stock quantity is tracked."""
    attrs = dict(listing.attributes or {})
    if attrs.get("stock") in (None, ""):
        return
    try:
        current = int(attrs.get("stock", 0))
    except (TypeError, ValueError):
        return
    new = max(0, current - int(quantity))
    attrs["stock"] = new
    listing.attributes = attrs
    listing.save(update_fields=["attributes", "updated_at"])
    StockMovement.objects.create(
        listing=listing,
        delta=-int(quantity),
        reason=StockMovement.Reason.SALE,
        note=f"Order {order.reference}",
        created_by=user,
    )


def restock(listing, quantity, user=None, note="Restock"):
    attrs = dict(listing.attributes or {})
    current = 0
    try:
        current = int(attrs.get("stock") or 0)
    except (TypeError, ValueError):
        current = 0
    attrs["stock"] = current + int(quantity)
    listing.attributes = attrs
    listing.save(update_fields=["attributes", "updated_at"])
    StockMovement.objects.create(listing=listing, delta=int(quantity), reason=StockMovement.Reason.RECEIVED, note=note, created_by=user)


# ------------------------------- order ops -------------------------------
def can_manage_order(user, order) -> bool:
    return user.is_authenticated and (user.is_platform_admin or order.seller_id == user.pk)


def can_view_order(user, order) -> bool:
    return user.is_authenticated and (user.is_platform_admin or order.client_id == user.pk or order.seller_id == user.pk)


def advance(order, action, user, note=""):
    """Order status transitions. POST-only at the view layer."""
    if order.client_id != user.pk and not can_manage_order(user, order):
        raise PermissionDenied("Not allowed.")
    S = Order.Status
    PS = Order.PaymentStatus
    DS = Order.DeliveryStatus
    if action == "cancel":
        if order.status in (S.DELIVERED, S.REFUNDED, S.RETURNED):
            raise ValidationError("This order can no longer be cancelled.")
        order.status = S.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        return order
    # seller / admin actions
    if not can_manage_order(user, order):
        raise PermissionDenied("Only the seller or admin can do that.")
    if action == "confirm":
        order.status = S.CONFIRMED
    elif action == "mark_paid":
        order.payment_status = PS.PAID
        order.status = S.PAID
        Payment.objects.create(order=order, amount=order.total, currency=order.currency, status=Payment.Status.PAID, recorded_by=user)
        try:
            from apps.promotions.services import commission_for

            commission_for(order)
        except Exception:  # noqa: BLE001
            pass
    elif action == "dispatch":
        order.status = S.SHIPPED
        order.delivery_status = DS.DISPATCHED
    elif action == "deliver":
        order.status = S.DELIVERED
        order.delivery_status = DS.DELIVERED
    elif action == "fail":
        order.delivery_status = DS.FAILED
    else:
        raise ValidationError("Unknown action.")
    if note:
        order.notes = (order.notes + "\n" + note).strip()[:500]
    order.save(update_fields=["status", "payment_status", "delivery_status", "notes", "updated_at"])
    return order


def request_return(user, order_item, reason, quantity=1):
    if order_item.order.client_id != user.pk and not can_manage_order(user, order_item.order):
        raise PermissionDenied("Not allowed.")
    ret = ReturnRequest.objects.create(
        order=order_item.order,
        order_item=order_item,
        reason=reason[:500],
        quantity=max(1, int(quantity)),
    )
    order = order_item.order
    order.status = Order.Status.RETURN_REQUESTED
    order.save(update_fields=["status", "updated_at"])
    return ret


def decide_return(user, ret, decision, refund_amount=Decimal("0")):
    if not can_manage_order(user, ret.order):
        raise PermissionDenied("Only the seller or admin can decide returns.")
    if decision == "approve":
        ret.status = ReturnRequest.Status.APPROVED
        ret.refund_amount = refund_amount or ret.order_item.line_total
    elif decision == "reject":
        ret.status = ReturnRequest.Status.REJECTED
    elif decision == "refund":
        ret.status = ReturnRequest.Status.REFUNDED
        order = ret.order
        order.status = Order.Status.REFUNDED
        order.payment_status = Order.PaymentStatus.REFUNDED
        order.save(update_fields=["status", "payment_status", "updated_at"])
        Payment.objects.create(
            order=order,
            amount=ret.refund_amount,
            currency=order.currency,
            status=Payment.Status.REFUNDED,
            recorded_by=user,
            transaction_reference="return refund",
        )
        ret.refund_amount = ret.refund_amount or ret.order_item.line_total
        # restock returned quantity
        try:
            restock(ret.order_item.listing, ret.quantity, user, note=f"Return {order.reference}")
        except Exception:  # noqa: BLE001
            pass
    else:
        raise ValidationError("Unknown decision.")
    ret.save(update_fields=["status", "refund_amount", "updated_at"] if hasattr(ret, "updated_at") else ["status", "refund_amount"])
    return ret


def inventory_report(user=None):
    """Low-stock + inventory report for `CAR_SPARE_PARTS` listings."""
    qs = Listing.objects.published().filter(category=Listing.Category.CAR_SPARE_PARTS)
    if user is not None and not user.is_platform_admin and user.is_authenticated:
        qs = qs.filter(owner=user)
    rows = []
    for listing in qs.iterator():
        attrs = listing.attributes or {}
        stock_val = attrs.get("stock")
        try:
            stock_n = int(stock_val) if stock_val not in (None, "") else None
        except (TypeError, ValueError):
            stock_n = None
        min_stock = attrs.get("min_stock")
        try:
            min_n = int(min_stock) if min_stock not in (None, "") else None
        except (TypeError, ValueError):
            min_n = None
        rows.append(
            {
                "listing": listing,
                "stock": stock_n,
                "min_stock": min_n,
                "low": stock_n is not None and min_n is not None and stock_n <= min_n,
                "out": stock_n == 0,
                "title": listing.title,
            }
        )
    return rows


# ------------------------------- CSV inventory import/export -------------------------------
INVENTORY_CSV_FIELDS = [
    "title",
    "category",
    "part_number",
    "brand",
    "stock",
    "min_stock",
    "price",
    "currency",
    "condition",
    "compatible_with",
    "listing_id",
]


def inventory_csv(user=None, queryset=None):
    """Render inventory rows to CSV string."""
    import csv
    import io

    qs = queryset if queryset is not None else Listing.objects.filter(category=Listing.Category.CAR_SPARE_PARTS)
    if user is not None and not user.is_platform_admin and user.is_authenticated:
        qs = qs.filter(owner=user)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=INVENTORY_CSV_FIELDS)
    writer.writeheader()
    for listing in qs.iterator():
        attrs = listing.attributes or {}
        writer.writerow(
            {
                "title": listing.title,
                "category": listing.category,
                "part_number": attrs.get("part_number", ""),
                "brand": attrs.get("brand", ""),
                "stock": attrs.get("stock", ""),
                "min_stock": attrs.get("min_stock", ""),
                "price": listing.price,
                "currency": listing.currency,
                "condition": attrs.get("condition", ""),
                "compatible_with": attrs.get("compatible_with", ""),
                "listing_id": listing.pk,
            }
        )
    return buf.getvalue()


def import_inventory_csv(user, file_obj, *, create=False):
    """Import `stock`, `min_stock`, `price`, `part_number`, `brand`, `condition`, `compatible_with` by `listing_id` or `title`. Returns counts."""
    import csv
    import io

    if hasattr(file_obj, "read"):
        content = file_obj.read()
        if isinstance(content, bytes):
            content = content.decode("utf-8-sig")
    else:
        content = str(file_obj)
    reader = csv.DictReader(io.StringIO(content))
    updated = created = skipped = 0
    for row in reader:
        listing = None
        if (row.get("listing_id") or "").strip().isdigit():
            listing = Listing.objects.filter(pk=int(row["listing_id"].strip())).first()
        if listing is None and (row.get("title") or "").strip():
            listing = Listing.objects.filter(title__iexact=row["title"].strip()).first()
        if listing is None:
            skipped += 1
            continue
        if listing.owner_id != user.pk and not user.is_platform_admin:
            skipped += 1
            continue
        attrs = dict(listing.attributes or {})
        for key in ("part_number", "brand", "condition", "compatible_with"):
            if (row.get(key) or "").strip():
                attrs[key] = row[key].strip()
        if (row.get("stock") or "").strip().isdigit():
            attrs["stock"] = int(row["stock"].strip())
        if (row.get("min_stock") or "").strip().isdigit():
            attrs["min_stock"] = int(row["min_stock"].strip())
        listing.attributes = attrs
        if (row.get("price") or "").strip():
            try:
                listing.price = Decimal(row["price"].strip())
            except Exception:  # noqa: BLE001
                pass
        listing.save(update_fields=["attributes", "price", "updated_at"])
        updated += 1
    return {"updated": updated, "created": created, "skipped": skipped}
