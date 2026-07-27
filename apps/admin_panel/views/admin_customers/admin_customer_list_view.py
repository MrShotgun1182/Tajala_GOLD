from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from customers import services

@staff_member_required
def AdminCustomerListView(request):
    """
    ویو مدیریت کاربران جهت دریافت اطلاعات از سرویس و رندر قالب
    """
    context = services.GetCustomerListAdminService(request)
    return render(request, 'admin_panel/admin_customers/admin_customer_list.html', context)