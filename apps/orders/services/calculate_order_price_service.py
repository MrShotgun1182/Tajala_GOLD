from decimal import Decimal
from typing import Dict
from products import models as products_models
from gold import utils


def CalculateOrderPriceService(product: products_models.ProductModel, gold_price_per_gram: Decimal) -> Dict[str, Decimal]:
    """
    محاسبه آنلاین اجزای فاکتور با استفاده از تابع محاسباتی مرجع تجلا گلد
    """
    return utils.CalculateGoldPriceUtil(
        gold_price_per_gram=gold_price_per_gram,
        weight=product.weight,
        wage_percent=product.wage_percent,
        profit_percent=product.profit_percent,
        other_costs=product.other_costs,
        tax_percent=product.tax_percent
    )