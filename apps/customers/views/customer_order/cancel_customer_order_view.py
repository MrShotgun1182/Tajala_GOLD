from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from orders import services as orders_services


@login_required(login_url='accounts:login')
@require_POST
def CancelCustomerOrderView(request, order_id: int):
    """
    ویوی پردازش لغو سفارش توسط مشتری (فقط به‌صورت POST)
    """
    # ۱. بررسی وجود پروفایل مشتری
    if not hasattr(request.user, 'customer_profile'):
        messages.error(request, "پروفایل مشتری برای حساب کاربری شما فعال نشده است.")
        return redirect('accounts:login')
        
    customer_id = request.user.customer_profile.id
    
    # ۲. فراخوانی سرویس لغو سفارش
    success, message = orders_services.CancelCustomerOrderService(
        customer_id=customer_id,
        order_id=order_id
    )
    
    # ۳. ثبت پیام برای کاربر بر اساس نتیجه
    if success:
        messages.success(request, message, extra_tags="order")
    else:
        messages.error(request, message, extra_tags="order")
        
    # ۴. هدایت کاربر به صفحه جزئیات همان سفارش
    return redirect('customers:customer_order_detail', order_id=order_id)