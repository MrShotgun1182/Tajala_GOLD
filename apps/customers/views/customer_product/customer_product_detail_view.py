from django.http import Http404
from django.shortcuts import render

from customers.services import CheckProductTargetedService
from gold.services import GetLatestGoldPriceService
from orders.services import CalculateOrderPriceService
from products.services import GetProductDetailService


def ProductDetailView(request, slug):
    product = GetProductDetailService(slug=slug)
    if not product:
        raise Http404("محصول مورد نظر یافت نشد.")
    variants = list(product.variants.all())
    available = [item for item in variants if item.stock]
    selected = next((v for v in available if v.weight == product.weight), None)
    if not selected and available:
        selected = available[0]
    if "variant" in request.GET:
        selected = next((v for v in variants if str(v.pk) == request.GET["variant"]), None)
        if not selected:
            raise Http404("وزن انتخابی معتبر نیست.")
    price = GetLatestGoldPriceService()
    price_data = None
    if price and price > 0 and selected and selected.stock:
        price_data = CalculateOrderPriceService(product, price, selected.weight)

    return render(request, "customers/customer_product/customer_product_detail.html", {
        "product": product, "variants": variants, "selected": selected,
        "is_targeted": CheckProductTargetedService(user=request.user, product=product),
        "price_data": price_data, "gold_price": price,
        "price_error": None if price_data else (
            "ناموجود" if not selected or not selected.stock else "قیمت طلا در دسترس نیست."
        ),
    })
