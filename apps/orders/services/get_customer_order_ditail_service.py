from typing import Optional
from orders import models

def GetCustomerOrderDetailService(customer_id: int, order_id: int) -> Optional[models.OrderModel]:
    """
    دریافت جزئیات یک سفارش مشخص با اطمینان از تعلق آن به مشتری مربوطه.
    """
    try:
        return models.OrderModel.objects.select_related(
            'product', 
            'product__category', 
            'customer'
        ).get(id=order_id, customer_id=customer_id)
    except models.OrderModel.DoesNotExist:
        return None