from django.db import transaction
from django.db.models import F

from orders.models import OrderModel
from products.models import ProductVariant


@transaction.atomic
def ChangeOrderStatusService(order_id, status, *, customer_id=None):
    if status not in dict(OrderModel.STATUS_CHOICES):
        return False, "وضعیت معتبر نیست."
    orders = OrderModel.objects.select_for_update()
    if customer_id is not None:
        orders = orders.filter(customer_id=customer_id)
    order = orders.filter(pk=order_id).first()
    if not order:
        return False, "سفارش یافت نشد."
    if order.status in ("CANCELLED", "REJECTED"):
        return False, "سفارش قبلاً لغو یا رد شده است."
    if customer_id is not None and (status != "CANCELLED" or order.status != "PENDING"):
        return False, "فقط سفارش در انتظار بررسی قابل لغو است."
    if status in ("CANCELLED", "REJECTED") and order.variant_id:
        ProductVariant.objects.filter(pk=order.variant_id).update(stock=F("stock") + order.quantity)
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    return True, f"وضعیت سفارش شماره {order.pk} به «{order.get_status_display()}» تغییر کرد."


def CancelCustomerOrderService(customer_id: int, order_id: int):
    if not customer_id:
        return False, "مشتری معتبر نیست."
    return ChangeOrderStatusService(order_id, "CANCELLED", customer_id=customer_id)
