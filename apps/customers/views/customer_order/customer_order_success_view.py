from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from orders import models


@login_required
def CustomerOrderSuccessView(request, order_id: int):
    """
    صفحه نمایش نتیجه ثبت موفق سفارش مشتری
    """
    customer = getattr(request.user, 'customer_profile', None)
    if not customer:
        return redirect('customers:customer_dashboard')

    # اطمینان از اینکه سفارش متعلق به همین مشتری است
    order = get_object_or_404(models.OrderModel, id=order_id, customer=customer)

    context = {
        'order': order,
    }
    return render(request, 'customers/customer_order/customer_order_success.html', context)