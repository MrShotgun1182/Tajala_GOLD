from django.db.models import Prefetch
from django.shortcuts import render

from categorys import services as categorys_services
from gold.services import GetLatestGoldPriceService
from orders.services import CalculateOrderPriceService
from products import services as products_services
from products.models import ProductImageModel


def AdminProductListView(request):
    products = products_services.GetActiveProductsService().prefetch_related(
        Prefetch("images", queryset=ProductImageModel.objects.order_by("pk"))
    )
    rate = GetLatestGoldPriceService()
    for product in products:
        images = [product.image, *(item.image for item in product.images.all())]
        product.card_photos = [image.url for image in images if image]
        if rate is None:
            continue

        variants = list(product.variants.all())
        # Keep a reference price visible to staff even when every size is sold out.
        weights = [v.weight for v in variants if v.stock] or [v.weight for v in variants] or [product.weight]
        product.card_price, product.card_weight = min(
            (CalculateOrderPriceService(product, rate, weight)["total_price"], weight)
            for weight in weights
        )
        product.multiple_prices = len(weights) > 1

    return render(request, "admin_panel/admin_products/admin_products_list.html", {
        "products": products,
        "categories": categorys_services.GetProductCategoriesService(),
        "gold_price": rate,
    })
