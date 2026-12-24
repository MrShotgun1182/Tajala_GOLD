from decimal import Decimal
from django.db import models
from customers import models as customers_models
from products import models as products_models

class OrderModel(models.Model):
    """
    مدل ثبت سفارشات مشتریان سیستم تجلا گلد
    """
    STATUS_CHOICES = (
        ('PENDING', 'در انتظار بررسی مدیریت'),
        ('APPROVED', 'تأییدشده توسط مدیریت'),
        ('PROCESSING', 'در حال ساخت / آماده‌سازی'),
        ('READY', 'آماده تحویل / ارسال'),
        ('REJECTED', 'رد شده'),
        ('CANCELLED', 'لغو شده توسط کاربر'),
    )

    customer = models.ForeignKey(
        customers_models.CustomerModel,
        on_delete=models.PROTECT,
        related_name='orders',
        verbose_name="مشتری"
    )
    product = models.ForeignKey(
        products_models.ProductModel,
        on_delete=models.PROTECT,
        related_name='orders',
        verbose_name="محصول سفارش داده شده"
    )
    # سفارش‌های قدیمی از موجودی کسر نشده‌اند و متغیر وزن ندارند.
    variant = models.ForeignKey(products_models.ProductVariant, null=True, editable=False,
                                on_delete=models.PROTECT, related_name="orders")
    quantity = models.PositiveIntegerField("تعداد", default=1)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name="وضعیت سفارش"
    )

    # ===== Snapshot ورودی‌های محاسبه قیمت در لحظه ثبت سفارش =====
    gold_price_per_gram = models.DecimalField(
        max_digits=18,
        decimal_places=3,
        verbose_name="قیمت هر گرم طلا خام (تومان)"
    )
    weight = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        verbose_name="وزن محصول (گرم)"
    )
    wage_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="درصد اجرت (%)"
    )
    profit_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="درصد سود (%)"
    )
    tax_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="درصد مالیات (%)"
    )
    other_costs = models.DecimalField(
        max_digits=16,
        decimal_places=1,
        default=Decimal('0'),
        verbose_name="هزینه‌های جانبی (تومان)"
    )

    # ===== فیلدهای زمانی =====
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت سفارش")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخرین به‌روزرسانی")

    class Meta:
        verbose_name = "سفارش مشتری"
        verbose_name_plural = "سفارشات مشتریان"
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="order_positive_quantity"),
        ]

    def __str__(self):
        return f"سفارش شماره {self.id} - {self.customer.full_name} ({self.product.title})"

    # =========================================================
    # محاسبه پویا (Dynamic Properties) بدون نیاز به ذخیره در دیتابیس
    # =========================================================
    @property
    def raw_gold_price(self) -> Decimal:
        """قیمت طلای خام"""
        return self.weight * self.gold_price_per_gram * self.quantity

    @property
    def wage_amount(self) -> Decimal:
        """مبلغ تومانی اجرت (درصد از طلای خام)"""
        return self.raw_gold_price * (self.wage_percent / Decimal('100'))

    @property
    def profit_amount(self) -> Decimal:
        """مبلغ تومانی سود (درصد از [طلای خام + اجرت])"""
        return (self.raw_gold_price + self.wage_amount) * (self.profit_percent / Decimal('100'))

    @property
    def tax_amount(self) -> Decimal:
        """مبلغ تومانی مالیات (درصد از [اجرت + سود])"""
        return (self.wage_amount + self.profit_amount) * (self.tax_percent / Decimal('100'))

    @property
    def total_other_costs(self):
        return self.other_costs * self.quantity

    @property
    def total_price(self) -> Decimal:
        """قیمت کل نهایی فاکتور"""
        if self.variant_id:
            from orders.services.calculate_order_price_service import CalculateOrderPriceService
            return CalculateOrderPriceService(self, self.gold_price_per_gram, self.weight, self.quantity)["total_price"]
        total = self.raw_gold_price + self.wage_amount + self.profit_amount + self.tax_amount + self.other_costs
        return round(total)