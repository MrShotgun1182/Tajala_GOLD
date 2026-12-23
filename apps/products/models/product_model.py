from django.db import IntegrityError, models, router, transaction
from django.utils.text import slugify
from categorys.models import ProductCategoryModel

class ProductModel(models.Model):
    """
    مدل محصولات بخش ویترین (کاتالوگ زیورآلات تجلا)
    """
    category = models.ForeignKey(
        ProductCategoryModel,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name="دسته‌بندی"
    )
    title = models.CharField(max_length=200, verbose_name="نام محصول/زیورآلات")
    slug = models.SlugField(
        max_length=250, unique=True, allow_unicode=True, editable=False, verbose_name="اسلاگ (URL)"
    )
    
    # وزن طلا فیلد بسیار حیاتی برای محاسبه ارزش روز است
    weight = models.DecimalField(max_digits=6, decimal_places=3, verbose_name="وزن (گرم)")
    
    description = models.TextField(blank=True, null=True, verbose_name="توضیحات محصول")
    image = models.ImageField(upload_to='products/', verbose_name="تصویر اصلی محصول")
    
    # ========== فیلدهای جدید برای محاسبه قیمت ==========
    profit_percent = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.00, 
        verbose_name="سود (%)"
    )
    
    wage_percent = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.00, 
        verbose_name="اجرت (%)"
    )
    
    other_costs = models.DecimalField(
        max_digits=15, 
        decimal_places=0, 
        default=0, 
        verbose_name="هزینه‌های جانبی (ریال)"
    )
    
    tax_percent = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.00, 
        verbose_name="مالیات (%)"
    )
    # ==================================================
    
    is_active = models.BooleanField(default=True, verbose_name="نمایش در ویترین")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخرین بروزرسانی")

    class Meta:
        verbose_name = "محصول ویترین"
        verbose_name_plural = "محصولات ویترین"

    def save(self, **kwargs):
        if not self._state.adding:
            return super().save(**kwargs)

        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        kwargs["using"] = using
        products = type(self).objects.using(using)
        base = slugify(self.title.replace("\u200c", " "), allow_unicode=True) or "product"
        limit = self._meta.get_field("slug").max_length
        number = 1
        while True:
            suffix = "" if number == 1 else f"-{number}"
            self.slug = base[:limit - len(suffix)].rstrip("-_") + suffix
            number += 1
            if products.filter(slug=self.slug).exists():
                continue
            try:
                with transaction.atomic(using=using):
                    return super().save(**kwargs)
            except IntegrityError:
                # ممکن است درخواست هم‌زمان همین اسلاگ را زودتر ثبت کرده باشد.
                if not products.filter(slug=self.slug).exists():
                    raise

    def __str__(self):
        return f"{self.title} ({self.weight} گرم)"


    @property
    def default_variant(self):
        available = [item for item in self.variants.all() if item.stock]
        if not available:
            return None
        return next((item for item in available if item.weight == self.weight), available[0])

    @property
    def available_stock(self):
        return sum(item.stock for item in self.variants.all())


class ProductVariant(models.Model):
    product = models.ForeignKey(ProductModel, related_name="variants", on_delete=models.CASCADE)
    weight = models.DecimalField("وزن (گرم)", max_digits=6, decimal_places=3)
    stock = models.PositiveIntegerField("موجودی", default=0)

    class Meta:
        ordering = ["weight"]
        constraints = [
            models.UniqueConstraint(fields=["product", "weight"], name="unique_product_weight"),
            models.CheckConstraint(condition=models.Q(weight__gt=0), name="positive_variant_weight"),
        ]

    @property
    def soot(self):
        return int(self.weight * 1000)
