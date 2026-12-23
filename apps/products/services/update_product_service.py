from django.db import transaction
from .inventory import save_inventory
from typing import List, Optional
from django.core.files.uploadedfile import UploadedFile
from products.models import ProductModel, ProductImageModel

@transaction.atomic
def UpdateProductService(
    product: ProductModel,
    category_id: Optional[int],
    title: str,
    weight: float,
    profit_percent: float,
    wage_percent: float,
    other_costs: float,
    inventory: dict,
    tax_percent: float,
    description: Optional[str],
    is_active: bool,
    image: Optional[UploadedFile] = None,
    gallery_images: Optional[List[UploadedFile]] = None
) -> ProductModel:
    """
    سرویس بروزرسانی اطلاعات محصول و افزودن تصاویر جدید به گالری
    """
    product.category_id = category_id
    product.title = title
    product.weight = weight
    product.profit_percent = profit_percent
    product.wage_percent = wage_percent
    product.other_costs = other_costs
    product.tax_percent = tax_percent
    product.description = description
    product.is_active = is_active

    # در صورتی که تصویر اصلی جدیدی آپلود شده باشد
    if image:
        product.image = image

    product.save()

    save_inventory(product, inventory)

    # افزودن تصاویر جدید به گالری فرعی در صورت وجود
    if gallery_images:
        for img in gallery_images:
            ProductImageModel.objects.create(
                product=product,
                image=img
            )

    return product