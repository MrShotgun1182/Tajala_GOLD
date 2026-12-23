from decimal import Decimal
from typing import Dict
from gold import utils


def CalculateOrderPriceService(
    product, gold_price_per_gram: Decimal, weight: Decimal | None = None, quantity: int = 1
) -> Dict[str, Decimal]:
    """
    محاسبه آنلاین اجزای فاکتور با استفاده از تابع محاسباتی مرجع تجلا گلد
    """
    return utils.CalculateGoldPriceUtil(
        gold_price_per_gram=gold_price_per_gram,
        weight=(product.weight if weight is None else weight) * quantity,
        wage_percent=product.wage_percent,
        profit_percent=product.profit_percent,
        other_costs=product.other_costs * quantity,
        tax_percent=product.tax_percent
    )