from django.shortcuts import render
from django.http import Http404
from products import services as products_services
from customers import services as customers_services
from gold import services as gold_services, utils as gold_utils


def ProductDetailView(request, slug):
    """
    ویو مدیریت درخواست نمایش جزئیات محصول و رندر تمپلیت
    """
    # دریافت اطلاعات محصول با تصاویر گالری
    product = products_services.GetProductDetailService(slug=slug)
    
    if not product:
        raise Http404("محصول مورد نظر یافت نشد 😐")
    
    # دریافت آخرین قیمت ثبت شده طلا از دیتابیس
    gold_price = gold_services.GetLatestGoldPriceService()
    
    # متغیرهای پیش‌فرض برای قیمت
    price_data = None
    gold_price_per_gram = None
    price_error = None
    
    if gold_price is None:
        price_error = "قیمت طلا در دسترس نیست. لطفاً بعداً مراجعه کنید."
    else:
        # محاسبه قیمت لحظه‌ای محصول با استفاده از یوتیل محاسباتی
        price_data = gold_utils.CalculateGoldPriceUtil(
            gold_price_per_gram=gold_price,
            weight=product.weight,
            wage_percent=product.wage_percent,
            profit_percent=product.profit_percent,
            other_costs=product.other_costs,
            tax_percent=product.tax_percent
        )
        gold_price_per_gram = gold_price
    
    # بررسی وضعیت نشان شدن محصول به عنوان هدف توسط کاربر جاری
    is_targeted = customers_services.CheckProductTargetedService(user=request.user, product=product)
    
    # آماده سازی کانتکست برای تمپلیت
    context = {
        'product': product,
        'is_targeted': is_targeted,
        'price_data': price_data,  # دیکشنری شامل: raw_gold_price, wage_amount, profit_amount, tax_amount, other_costs, total_price
        'price_error': price_error,  # در صورت عدم وجود قیمت طلا
    }
    
    return render(request, 'customers/customer_product/customer_product_detail.html', context)