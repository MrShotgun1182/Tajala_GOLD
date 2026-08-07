from django.shortcuts import get_object_or_404
from products import models

def GetProductForAdminService(slug: str) -> models.ProductModel:
    """
    دریافت یک محصول خاص بر اساس اسلاگ بدون محدودیت فعال بودن (ویژه پنل مدیریت)
    """
    return get_object_or_404(models.ProductModel, slug=slug)