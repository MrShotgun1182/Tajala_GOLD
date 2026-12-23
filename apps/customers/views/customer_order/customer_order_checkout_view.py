from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from gold.services import GetLatestGoldPriceService
from orders.services import CalculateOrderPriceService, CreateOrderService, OrderError
from products.models import ProductModel


class SelectionForm(forms.Form):
    variant = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    quantity = forms.IntegerField(min_value=1, max_value=2147483647)


@login_required
@require_http_methods(["GET", "POST"])
def CustomerOrderCheckoutView(request, slug):
    product = get_object_or_404(ProductModel, slug=slug, is_active=True)
    customer = getattr(request.user, "customer_profile", None)
    if not customer:
        messages.error(request, "لطفاً ابتدا پروفایل کاربری خود را تکمیل کنید.")
        return redirect("customers:customer_dashboard")

    data = request.POST if request.method == "POST" else request.GET.copy()
    if request.method == "GET":
        # نشانی قدیمی پیش‌فاکتور برای محصول تک‌وزنی
        if "variant" not in data:
            options = list(product.variants.values_list("pk", flat=True)[:2])
            if len(options) == 1:
                data["variant"] = options[0]
        data.setdefault("quantity", 1)
    form = SelectionForm(data)
    try:
        if not form.is_valid():
            raise OrderError("وزن و تعداد معتبر انتخاب کنید.")
        quantity = form.cleaned_data["quantity"]
        variant = product.variants.filter(pk=form.cleaned_data["variant"], stock__gte=quantity).first()
        if not variant:
            raise OrderError("موجودی وزن انتخابی برای این تعداد کافی نیست.")
        if request.method == "POST":
            order = CreateOrderService(
                customer, product, variant.pk, quantity, expected_total=data.get("quoted_total", "")
            )
            messages.success(request, f"سفارش شماره {order.pk} با موفقیت ثبت شد.")
            return redirect("customers:order_success", order_id=order.pk)
        price = GetLatestGoldPriceService()
        if not price or price <= 0:
            raise OrderError("قیمت روز طلا در دسترس نیست.")
    except OrderError as error:
        messages.error(request, str(error))
        return redirect("customers:product_detail", slug=slug)

    return render(request, "customers/customer_order/customer_order_checkout.html", {
        "product": product, "variant": variant, "quantity": quantity,
        "price_breakdown": CalculateOrderPriceService(product, price, variant.weight, quantity),
    })
