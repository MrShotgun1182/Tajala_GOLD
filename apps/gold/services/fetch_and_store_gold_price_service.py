import logging
import os
from datetime import datetime, timedelta

import requests

from gold.models import GoldPrice
from .get_latest_Gold_price_service import publication_window

logger = logging.getLogger(__name__)
URL = "https://arzhaam.ir/api/rates/latest/gold_18"


def _parse_rate(data):
    if not isinstance(data, dict) or data.get("assetId") != "gold_18":
        raise ValueError
    toman = data.get("price")
    # GoldPrice holds at most ten integer digits in rials.
    if type(toman) is not int or not 0 < toman < 1_000_000_000:
        raise ValueError
    timestamp = data.get("updatedAt")
    if not isinstance(timestamp, str) or "T" not in timestamp:
        raise ValueError
    published_at = datetime.fromisoformat(timestamp)
    cutoff, now = publication_window()
    if published_at.utcoffset() != timedelta(0) or not cutoff < published_at <= now:
        raise ValueError
    return published_at, toman * 10


def FetchAndStoreGoldPriceService() -> bool:
    key = os.environ.get("ARZHAAM_APP_KEY", "").strip()
    if not key:
        logger.warning("Gold refresh disabled: ARZHAAM_APP_KEY is missing")
        return False

    try:
        response = requests.get(
            URL, headers={"X-App-Key": key}, timeout=(3, 10), verify=True, allow_redirects=False
        )
        if response.status_code != 200:
            logger.warning("Gold provider returned HTTP %s", response.status_code)
            return False
        published_at, price = _parse_rate(response.json())
    except (requests.RequestException, ValueError, OverflowError):
        logger.warning("Gold provider unavailable or response invalid or expired")
        return False

    # Repeated polls must not extend the lifetime of a quote.
    record, _ = GoldPrice.objects.get_or_create(
        published_at=published_at, defaults={"price": price}
    )
    if record.price != price:
        logger.warning("Conflicting gold prices for one publication time")
        return False
    return True
