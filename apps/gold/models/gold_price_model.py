from django.db import models

class GoldPrice(models.Model):
    price = models.DecimalField(max_digits=13, decimal_places=3, verbose_name="قیمت (تومان)")
    # Historical rows have no verified publication time or unit.
    published_at = models.DateTimeField("زمان انتشار نرخ", null=True, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان ثبت در سیستم")

    class Meta:
        app_label = 'gold'
        verbose_name = "قیمت طلا"
        verbose_name_plural = "تاریخچه قیمت طلا"
        ordering = ['-created_at'] 

    def __str__(self):
        return f"{self.price} ({self.created_at.strftime('%H:%M:%S')})"


class GoldRefreshGate(models.Model):
    """One durable reservation shared by every worker and manual execution."""
    next_allowed_at = models.DateTimeField()
