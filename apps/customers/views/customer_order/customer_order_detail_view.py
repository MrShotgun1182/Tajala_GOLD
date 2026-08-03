from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from orders import services as orders_services


@login_required(login_url='accounts:login')
def CustomerOrderDetailView(request, order_id: int):
    """
    ویوی نمایش جزئیات فاکتور و وضعیت یک سفارش مشخص برای مشتری
    """

    if not hasattr(request.user, 'customer_profile'):
        return redirect('accounts:login')
        
    customer_id = request.user.customer_profile.id
    
    order = orders_services.GetCustomerOrderDetailService(
        customer_id=customer_id, 
        order_id=order_id
    )
    
    # ۳. اگر سفارشی یافت نشد یا متعلق به کاربر نبود
    if not order:
        return redirect('customers:customer_dashboard')
    
    context = {
        'order': order,
    }
    
    return render(request, 'customers/customer_order/customer_order_detail.html', context=context)