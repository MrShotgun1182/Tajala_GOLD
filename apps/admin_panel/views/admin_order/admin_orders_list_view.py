from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from orders import services as orders_services
from orders.models import OrderModel


@login_required(login_url='accounts:login')
def AdminOrdersListView(request):
    """
    ویوی مدیریت جهت مشاهده، جستجو و فیلتر لیست تمامی سفارشات مشتریان
    """
    # ۱. بررسی سطح دسترسی کاربر (فقط مدیران سیستم)
    if request.user.role != 'admin' and not request.user.is_staff:
        return redirect('accounts:login')
        
    if request.method == "POST":
        order_id = request.POST.get("order_id", "")
        if order_id.isdecimal() and len(order_id) <= 18:
            ok, message = orders_services.ChangeOrderStatusService(int(order_id), request.POST.get("status"))
            (messages.success if ok else messages.error)(request, message)
        else:
            messages.error(request, "شماره سفارش معتبر نیست.")
        return redirect("admin_panel:admin_orders_list")

    # ۲. دریافت پارامترهای جستجو، فیلتر و شماره صفحه از URL
    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('q', '').strip()
    page_number = request.GET.get('page', 1)
    
    # ۳. فراخوانی لایه سرویس جهت دریافت کوئری سفارشات
    orders_queryset = orders_services.GetAllOrdersService(
        status=status_filter if status_filter else None,
        search_query=search_query if search_query else None
    )
    
    # ۴. اعمال صفحه‌بندی (۱۵ سفارش در هر صفحه)
    paginator = Paginator(orders_queryset, 15)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
        'status_choices': OrderModel.STATUS_CHOICES,
        'selected_status': status_filter,
        'search_query': search_query,
    }
    
    return render(request, 'admin_panel/admin_orders/admin_orders_list.html', context=context)