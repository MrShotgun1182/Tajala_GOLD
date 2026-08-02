from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from orders import models


@login_required
def CustomerOrderDetailView(request, order_id: int):
    """
    نمایش ریز جزئیات و فاکتور یک سفارش مشخص
    """
    customer = getattr(request.user, 'customer_profile', None)
    if not customer:
        return redirect('customers:customer_dashboard')

    order = get_object_or_404(models.OrderModel, id=order_id, customer=customer)

    context = {
        'order': order,
    }
    return render(request, 'customers/customer_order/customer_order_detail.html', context)