import logging
import os
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from email.utils import parsedate_to_datetime

import requests
from django.db import transaction
from django.db.models.functions import Now
from django.utils import timezone

from gold.models import GoldPrice, GoldRefreshGate
from .get_latest_Gold_price_service import publication_window

logger = logging.getLogger(__name__)
URL = "https://api.arzdigital.com/v1/prices"
SLUG = "gold-gerami-18"
MIN_INTERVAL = timedelta(minutes=6)


@transaction.atomic(durable=True)
def _reserve_attempt():
    # Commit before HTTP so a timeout, crash or rejected payload still costs a slot.
    GoldRefreshGate.objects.get_or_create(pk=1, defaults={"next_allowed_at": Now()})
    return GoldRefreshGate.objects.filter(pk=1, next_allowed_at__lte=Now()).update(
        next_allowed_at=Now() + MIN_INTERVAL
    ) == 1


def _defer(retry_after):
    try:
        if retry_after.isascii() and retry_after.isdecimal():
            deadline = timezone.now() + timedelta(seconds=int(retry_after))
        else:
            deadline = parsedate_to_datetime(retry_after)
            if timezone.is_naive(deadline):
                return
    except (TypeError, ValueError, OverflowError):
        return
    GoldRefreshGate.objects.filter(pk=1, next_allowed_at__lt=deadline).update(next_allowed_at=deadline)


def _parse_rate(payload):
    if not isinstance(payload, dict) or payload.get("status") != "success":
        raise ValueError
    data = payload.get("data")
    item = data.get(SLUG) if isinstance(data, dict) else None
    if not isinstance(item, dict):
        raise ValueError
    # price is USD. Only price_irt is toman per gram of 18K gold.
    toman = item.get("price_irt")
    if type(toman) not in (int, Decimal) or not Decimal(toman).is_finite():
        raise ValueError
    if not 0 < toman < 1_000_000_000:
        raise ValueError
    price = (Decimal(toman) * 10).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if not 0 < price < 10_000_000_000:
        raise ValueError
    timestamp = item.get("updated_at")
    if not isinstance(timestamp, str) or "T" not in timestamp:
        raise ValueError
    published_at = datetime.fromisoformat(timestamp)
    cutoff, now = publication_window()
    if published_at.utcoffset() != timedelta(0) or not cutoff < published_at <= now:
        raise ValueError
    return published_at, price


def FetchAndStoreGoldPriceService() -> bool | None:
    """Return None when the shared gate skips an attempt, False on failure."""
    key = os.environ.get("ARZDIGITAL_API_KEY", "").strip()
    if not key:
        logger.warning("Gold refresh disabled: ARZDIGITAL_API_KEY is missing")
        return False
    if not _reserve_attempt():
        return None

    try:
        response = requests.get(
            URL, params={"slugs": SLUG}, headers={"X-API-Key": key},
            timeout=(3, 10), verify=True, allow_redirects=False,
        )
        if response.status_code == 429:
            _defer(response.headers.get("Retry-After", ""))
        if response.status_code != 200:
            logger.warning("Gold provider returned HTTP %s", response.status_code)
            return False
        published_at, price = _parse_rate(response.json(parse_float=Decimal))
    except (requests.RequestException, ValueError, OverflowError, ArithmeticError):
        logger.warning("Gold provider unavailable or response invalid or expired")
        return False

    record, _ = GoldPrice.objects.get_or_create(
        published_at=published_at, defaults={"price": price}
    )
    if record.price != price:
        logger.warning("Conflicting gold prices for one publication time")
        return False
    return True
