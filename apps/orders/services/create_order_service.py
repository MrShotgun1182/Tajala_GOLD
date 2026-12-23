from django.db import transaction
from django.db.models import F

from gold.services import GetLatestGoldPriceService
from orders.models import OrderModel
from products.models import ProductModel, ProductVariant
from .calculate_order_price_service import CalculateOrderPriceService


class OrderError(ValueError):
    pass


@transaction.atomic
def CreateOrderService(customer, product, variant_id, quantity=1, *, expected_total=None):
    if type(quantity) is not int or not 1 <= quantity <= 2147483647:
        raise OrderError("تعداد سفارش معتبر نیست.")
    # ترتیب قفل‌ها با ویرایش موجودی در پنل یکسان است.
    product = ProductModel.objects.select_for_update().filter(pk=product.pk, is_active=True).first()
    if not product:
        raise OrderError("محصول در دسترس نیست.")
    variant = product.variants.filter(pk=variant_id).first()
    if not variant or not ProductVariant.objects.filter(pk=variant.pk, stock__gte=quantity).update(
        stock=F("stock") - quantity
    ):
        raise OrderError("موجودی وزن انتخابی برای این تعداد کافی نیست.")
    price = GetLatestGoldPriceService()
    if not price or price <= 0:
        raise OrderError("قیمت روز طلا در دسترس نیست.")
    if expected_total is not None:
        total = CalculateOrderPriceService(product, price, variant.weight, quantity)["total_price"]
        if str(total) != expected_total:
            raise OrderError("مبلغ سفارش تغییر کرده است. پیش‌فاکتور جدید را بررسی کنید.")
    return OrderModel.objects.create(
        customer=customer, product=product, variant=variant, quantity=quantity,
        gold_price_per_gram=price, weight=variant.weight,
        wage_percent=product.wage_percent, profit_percent=product.profit_percent,
        tax_percent=product.tax_percent, other_costs=product.other_costs,
    )
