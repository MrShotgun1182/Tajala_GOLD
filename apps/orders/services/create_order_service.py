from decimal import Decimal
from gold.models import GoldPrice
from customers import models as customers_models
from products import models as products_models
from orders import models as orders_models


def CreateOrderService(customer: customers_models.CustomerModel, product: products_models.ProductModel) -> orders_models.OrderModel:
    """
    دریافت قیمت لحظه‌ای طلا، قفل کردن مقادیر و ثبت قطعی سفارش در دیتابیس
    """
    latest_gold = GoldPrice.objects.first()
    gold_price_per_gram = Decimal(str(latest_gold.price)) if latest_gold else Decimal('0')

    order = orders_models.OrderModel.objects.create(
        customer=customer,
        product=product,
        status='PENDING',
        gold_price_per_gram=gold_price_per_gram,
        weight=product.weight,
        wage_percent=product.wage_percent,
        profit_percent=product.profit_percent,
        tax_percent=product.tax_percent,
        other_costs=product.other_costs,
    )
    return order