from django.shortcuts import get_object_or_404
from customers import models

def GetCustomerDitailByIdService(customer_id: int) -> models.CustomerModel:
    """
    دریافت پروفایل مشتری بر اساس ID جهت ویرایش در پنل مدیریت
    """
    return get_object_or_404(models.CustomerModel, id=customer_id)