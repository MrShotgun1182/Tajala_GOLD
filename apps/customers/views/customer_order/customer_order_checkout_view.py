from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from products import models as products_models
from gold import services as gold_services
from orders import services as orders_services


@login_required
def CustomerOrderCheckoutView(request, slug: str):
    """
    ویوی پیش‌فاکتور و ثبت سفارش آنلاین برای مشتری
    """
    product = get_object_or_404(products_models.ProductModel, slug=slug, is_active=True)
    customer = getattr(request.user, 'customer_profile', None)

    # بررسی کامل بودن پروفایل مشتری
    if not customer:
        messages.error(request, "لطفاً ابتدا پروفایل کاربری خود را تکمیل کنید.")
        return redirect('customers:customer_dashboard')

    # دریافت آخرین قیمت روز طلا از لایه سرویس اختصاصی gold
    latest_gold_price = gold_services.GetLatestGoldPriceService()
    gold_price_per_gram = Decimal(str(latest_gold_price)) if latest_gold_price else Decimal('0')

    # محاسبه اجزای قیمت با استفاده از سرویس مرجع محاسبات
    price_breakdown = orders_services.CalculateOrderPriceService(
        product=product,
        gold_price_per_gram=gold_price_per_gram
    )

    # پردازش ثبت سفارش نهایی
    if request.method == 'POST':
        order = orders_services.CreateOrderService(customer=customer, product=product)
        messages.success(request, f"سفارش شماره #{order.id} با موفقیت ثبت شد.")
        return redirect('customers:order_success', order_id=order.id)

    context = {
        'product': product,
        'price_breakdown': price_breakdown,
    }
    return render(request, 'customers/customer_order/customer_order_checkout.html', context)