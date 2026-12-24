from itertools import zip_longest

from django import forms
from django.utils.crypto import salted_hmac
from django.core.exceptions import ValidationError
from products.models import ProductModel, ProductImageModel


class ProductForm(forms.ModelForm):
    stock = forms.IntegerField(min_value=0, max_value=2147483647, initial=0, label="موجودی")
    inventory_version = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        variants = []
        if self.instance.pk:
            queryset = self.instance.variants.all()
            if self.is_bound:
                queryset = queryset.select_for_update()
            variants = list(queryset)
        self.current = {item.weight: item for item in variants}
        primary = self.current.get(self.instance.weight)
        self.initial["stock"] = primary.stock if primary else 0
        version = [(item.pk, str(item.weight), item.stock) for item in variants]
        self.initial["inventory_version"] = salted_hmac("inventory", str(version)).hexdigest()
        self.extra_rows = [(str(item.weight), item.stock) for item in variants if item != primary]
        if self.is_bound:
            if hasattr(self.data, "getlist"):
                weights = self.data.getlist("extra_weight")
                stocks = self.data.getlist("extra_stock")
            else:
                weights = self.data.get("extra_weight", [])
                stocks = self.data.get("extra_stock", [])
            self.extra_rows = list(zip_longest(weights, stocks, fillvalue=""))

    def clean(self):
        data = super().clean()
        if self.instance.pk and data.get("inventory_version") != self.initial["inventory_version"]:
            raise ValidationError("موجودی تغییر کرده است. صفحه را دوباره بارگیری کنید و مقادیر را بررسی کنید.")
        if "weight" not in data or "stock" not in data:
            return data
        inventory = {data["weight"]: data["stock"]}
        for weight, stock in self.extra_rows:
            try:
                weight = self.fields["weight"].clean(weight)
                stock = self.fields["stock"].clean(stock)
            except ValidationError:
                raise ValidationError("برای هر وزن حداکثر سه رقم اعشار و برای موجودی عدد صحیح نامنفی وارد کنید.")
            if weight <= 0 or weight in inventory:
                raise ValidationError("وزن‌ها باید مثبت و غیرتکراری باشند.")
            inventory[weight] = stock
        for weight, item in self.current.items():
            if weight not in inventory and item.orders.exists():
                raise ValidationError(f"وزن {weight} سابقه سفارش دارد. موجودی آن را صفر کنید و ردیف را نگه دارید.")
        data["inventory"] = inventory
        return data

    class Meta:
        model = ProductModel
        fields = [
            'category',
            'title',
            'weight',
            'profit_percent',
            'wage_percent',
            'other_costs',
            'tax_percent',
            'description',
            'image',
            'is_active',
        ]

    def clean_weight(self):
        """
        اعتبارسنجی اختصاصی وزن طلا جهت جلوگیری از وارد شدن وزن صفر یا منفی
        """
        weight = self.cleaned_data.get('weight')
        if weight is not None and weight <= 0:
            raise ValidationError("وزن طلا باید عددی مثبت و بزرگتر از صفر باشد.")
        return weight

    def clean_profit_percent(self):
        """
        اعتبارسنجی درصد سود
        """
        profit_percent = self.cleaned_data.get('profit_percent')
        if profit_percent is not None and profit_percent < 0:
            raise ValidationError("درصد سود نمی‌تواند عددی منفی باشد.")
        return profit_percent

    def clean_wage_percent(self):
        """
        اعتبارسنجی درصد اجرت
        """
        wage_percent = self.cleaned_data.get('wage_percent')
        if wage_percent is not None and wage_percent < 0:
            raise ValidationError("درصد اجرت نمی‌تواند عددی منفی باشد.")
        return wage_percent

    def clean_other_costs(self):
        """
        اعتبارسنجی هزینه‌های جانبی (تومان)
        """
        other_costs = self.cleaned_data.get('other_costs')
        if other_costs is not None and other_costs < 0:
            raise ValidationError("هزینه‌های جانبی نمی‌تواند عددی منفی باشد.")
        return other_costs

    def clean_tax_percent(self):
        """
        اعتبارسنجی درصد مالیات
        """
        tax_percent = self.cleaned_data.get('tax_percent')
        if tax_percent is not None and tax_percent < 0:
            raise ValidationError("درصد مالیات نمی‌تواند عددی منفی باشد.")
        return tax_percent


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImageModel
        fields = ['image']