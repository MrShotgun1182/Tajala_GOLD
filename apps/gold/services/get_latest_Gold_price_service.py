from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from gold.models import GoldPrice


def publication_window():
    now = timezone.now()
    return now - timedelta(seconds=settings.GOLD_RATE_MAX_AGE_SECONDS), now


def GetLatestGoldPriceService() -> Decimal | None:
    """Only verified, unexpired toman prices may be displayed or used for sales."""
    cutoff, now = publication_window()
    return (
        GoldPrice.objects.filter(published_at__gt=cutoff, published_at__lte=now, price__gt=0)
        .order_by("-published_at").values_list("price", flat=True).first()
    )
