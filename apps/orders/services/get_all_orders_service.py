from typing import Optional
from django.db.models import QuerySet, Q
from orders import models


def GetAllOrdersService(
    status: Optional[str] = None, 
    search_query: Optional[str] = None
) -> QuerySet[models.OrderModel]:
    """
    سرویس دریافت تمامی سفارشات مشتریان برای پنل مدیریت.
    
    پارامترها:
        status (str, optional): فیلتر بر اساس وضعیت سفارش (مانند PENDING, APPROVED, ...)
        search_query (str, optional): عبارت جستجو در شماره سفارش، نام/فامیلی، شماره تماس مشتری یا نام محصول
        
    خروجی:
        QuerySet[models.OrderModel]: لیست بهینه‌سازی شده سفارشات
    """
    # ۱. بهینه‌سازی ارتباطات دیتابیس جهت جلوگیری از N+1 Query
    queryset = models.OrderModel.objects.select_related(
        'customer',
        'customer__user',
        'product',
        'product__category'
    )
    
    # ۲. اعمال فیلتر وضعیت در صورت ارسال
    if status:
        queryset = queryset.filter(status=status)
        
    # ۳. اعمال جستجوی متنی در صورت ارسال
    if search_query:
        search_query = search_query.strip()
        queryset = queryset.filter(
            Q(id__icontains=search_query) |
            Q(customer__first_name__icontains=search_query) |
            Q(customer__last_name__icontains=search_query) |
            Q(customer__user__phone_number__icontains=search_query) |
            Q(product__title__icontains=search_query)
        )
        
    return queryset.order_by('-created_at')