from typing import Tuple
from orders import models


def CancelCustomerOrderService(customer_id: int, order_id: int) -> Tuple[bool, str]:
    """
    سرویس لغو سفارش توسط مشتری.
    
    ورودی‌ها:
        customer_id (int): شناسه پروفایل مشتری
        order_id (int): شناسه سفارش مورد نظر
        
    خروجی:
        Tuple[bool, str]: یک تاپل شامل (وضعیت موفقیت/شکست, پیام مناسب برای کاربر)
    """
    try:
        # ۱. دریافت سفارش با اطمینان از مالکیت کاربر
        order = models.OrderModel.objects.get(id=order_id, customer_id=customer_id)
    except models.OrderModel.DoesNotExist:
        return False, "سفارش مورد نظر یافت نشد یا شما دسترسی به آن را ندارید."

    # ۲. بررسی وضعیت‌های غیرقابل لغو
    if order.status == 'CANCELLED':
        return False, "این سفارش قبلاً لغو شده است."
        
    if order.status != 'PENDING':
        return False, "امکان لغو سفارشی که وارد مراحل پردازش یا تأیید مدیریت شده است وجود ندارد."

    # ۳. لغو سفارش و ذخیره تغییرات
    order.status = 'CANCELLED'
    order.save(update_fields=['status', 'updated_at'])

    return True, f"سفارش شماره {order.id} با موفقیت لغو شد."