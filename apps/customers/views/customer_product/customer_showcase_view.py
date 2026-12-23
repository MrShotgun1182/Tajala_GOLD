from django.shortcuts import render
from categorys.models import ProductCategoryModel
from customers import services
from gold.services import GetLatestGoldPriceService
from orders.services import CalculateOrderPriceService

def CustomerShowcaseView(request):
    """
    ویو رندر کاتالوگ و ویترین زیورآلات بر اساس استانداردهای تفکیک لایه‌ها
    """
    selected_category = request.GET.get('category', 'all')
    
    # فراخوانی لایه سرویس برای دریافت محصولات فعال
    products = services.GetActiveProductsService(category_slug=selected_category)
    
    price = GetLatestGoldPriceService()
    for product in products:
        product.preview_variant = product.default_variant
        if price and product.preview_variant:
            product.preview_price = CalculateOrderPriceService(
                product, price, product.preview_variant.weight
            )["total_price"]

    # دریافت تمام دسته‌بندی‌ها برای داینامیک کردن دکمه‌های فیلتر بالایی
    categories = ProductCategoryModel.objects.all()
    
    context = {
        'products': products,
        'gold_price': price,
        'categories': categories,
        'current_category': selected_category
    }
    
    return render(request, 'customers/customer_product/customer_showcase.html', context)