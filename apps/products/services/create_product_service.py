from django.db import transaction
from .inventory import save_inventory
from products import models
from decimal import Decimal
from django.core.files.uploadedfile import UploadedFile
from typing import Optional, List


@transaction.atomic
def CreateProductService(
    category_id: int,
    title: str,
    weight: Decimal,
    image: UploadedFile,
    profit_percent: Decimal,
    wage_percent: Decimal,
    other_costs: int,
    inventory: dict,
    tax_percent: Decimal,
    description: Optional[str] = None,
    is_active: bool = True,
    gallery_images: Optional[List[UploadedFile]] = None
) -> models.ProductModel:
    """
    تابع خالص برای ایجاد محصول جدید همراه با مدیریت گالری تصاویر فرعی
    
    Args:
        category_id: شناسه دسته‌بندی
        title: عنوان محصول
        weight: وزن محصول به گرم
        image: تصویر اصلی
        profit_percent: درصد سود
        wage_percent: درصد اجرت
        other_costs: هزینه‌های جانبی (تومان)
        tax_percent: درصد مالیات
        description: توضیحات (اختیاری)
        is_active: وضعیت فعال بودن (پیش‌فرض True)
        gallery_images: لیست تصاویر گالری (اختیاری)
    
    Returns:
        models.ProductModel: نمونه ایجاد شده از محصول
    """
    # ایجاد محصول با تمام فیلدها
    product = models.ProductModel.objects.create(
        category_id=category_id,
        title=title,
        weight=weight,
        image=image,
        description=description,
        profit_percent=profit_percent,
        wage_percent=wage_percent,
        other_costs=other_costs,
        tax_percent=tax_percent,
        is_active=is_active
    )
    
    save_inventory(product, inventory)

    # اگر تصاویر فرعی برای گالری ارسال شده بود، ذخیره می‌کنیم
    if gallery_images:
        for img in gallery_images:
            models.ProductImageModel.objects.create(product=product, image=img)
            
    return product