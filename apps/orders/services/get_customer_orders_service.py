from typing import Optional
from django.db.models import QuerySet
from orders import models


def GetCustomerOrdersService(customer_id: int, status: Optional[str] = None) -> QuerySet[models.OrderModel]:
    """
    دریافت لیست کامل سفارش‌های یک مشتری به همراه بهینه‌سازی کوئری‌های مربوط به محصول.
    """
    queryset = models.OrderModel.objects.filter(customer_id=customer_id).select_related(
        'product', 
        'product__category'
    )
    
    if status:
        queryset = queryset.filter(status=status)
        
    return queryset
