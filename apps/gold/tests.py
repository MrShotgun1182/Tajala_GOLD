import os
from datetime import timedelta
from unittest.mock import patch

import requests
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from gold.models import GoldPrice
from gold.services import FetchAndStoreGoldPriceService, GetLatestGoldPriceService
from gold.tasks import GetGoldPriceTask
from orders.models import OrderModel
from orders.tests import InventoryFixture


@override_settings(GOLD_RATE_MAX_AGE_SECONDS=600)
class GoldFeedTests(InventoryFixture, TestCase):
    def setUp(self):
        super().setUp()
        GoldPrice.objects.all().delete()
        self.client.force_login(self.user)
        self.detail = reverse("customers:product_detail", args=[self.product.slug])
        self.catalog = reverse("customers:showcase")
        self.published = timezone.now() - timedelta(seconds=30)
        self.payload = {
            "assetId": "gold_18", "price": 100000,
            "updatedAt": self.published.isoformat().replace("+00:00", "Z"),
        }
        self.enterContext(patch.dict(os.environ, ARZHAAM_APP_KEY="test-only"))
        self.get = self.enterContext(patch("gold.services.fetch_and_store_gold_price_service.requests.get"))
        self.get.return_value.status_code = 200
        self.get.return_value.json.return_value = self.payload

    def test_rate_display_and_order(self):
        self.assertTrue(GetGoldPriceTask.run())
        self.get.assert_called_once_with(
            "https://arzhaam.ir/api/rates/latest/gold_18", headers={"X-App-Key": "test-only"},
            timeout=(3, 10), verify=True, allow_redirects=False,
        )
        self.assertEqual(GetLatestGoldPriceService(), 1000000)
        self.assertContains(self.client.get(self.catalog), "۲۳۳,۸۹۰ ریال")
        middle = self.product.variants.create(weight="0.300", stock=1)
        for option, expected in [(self.small, 233890), (middle, 350785), (self.large, 467680)]:
            response = self.client.get(self.detail, {"variant": option.pk})
            self.assertEqual(response.context["price_data"]["total_price"], expected)
            self.assertContains(response, "۱,۰۰۰,۰۰۰")
        self.client.post(self.url, {"variant": self.large.pk, "quantity": 2, "quoted_total": "935360"})
        order = OrderModel.objects.get()
        self.assertEqual(order.total_price, 935360)
        self.assertEqual(order.gold_price_per_gram, 1000000)

    def test_duplicate_does_not_extend_validity_or_allow_stale_checkout(self):
        GoldPrice.objects.create(price=888888)
        self.assertIsNone(GetLatestGoldPriceService())
        self.assertTrue(FetchAndStoreGoldPriceService())
        self.assertTrue(FetchAndStoreGoldPriceService())
        self.assertEqual(GoldPrice.objects.count(), 2)
        data = {"variant": self.small.pk, "quantity": 1}
        total = self.client.get(self.url, data).context["price_breakdown"]["total_price"]
        with self.settings(GOLD_RATE_MAX_AGE_SECONDS=10):
            self.assertIsNone(GetLatestGoldPriceService())
            self.assertContains(self.client.get(self.catalog), "قیمت در دسترس نیست")
            page = self.client.get(self.detail)
            self.assertContains(page, "قیمت طلا در دسترس نیست")
            self.assertNotContains(page, 'name="quantity"')
            self.client.post(self.url, {**data, "quoted_total": str(total)})
            self.assertFalse(OrderModel.objects.exists())
            self.assertEqual(self.product.available_stock, 3)

    def test_invalid_payloads(self):
        invalid = [None, [], {}, {"assetId": "gold_24"}]
        invalid.extend({"price": v} for v in [0, -1, True, 1.2, "123", None, 10**9])
        invalid.extend({"updatedAt": v} for v in [
            None, "invalid", "2026-01-01T10:00:00", (timezone.now() + timedelta(minutes=5)).isoformat(),
            (timezone.now() - timedelta(minutes=11)).isoformat(),
        ])
        with self.assertLogs("gold", "WARNING"):
            for value in invalid:
                self.get.return_value.json.return_value = (
                    {**self.payload, **value} if value else value
                )
                self.assertFalse(FetchAndStoreGoldPriceService())
        self.assertFalse(GoldPrice.objects.exists())

    def test_failed_refresh_does_not_leak_key_or_overwrite_last_good_rate(self):
        with self.assertLogs("gold", "WARNING") as logs:
            with patch.dict(os.environ, ARZHAAM_APP_KEY=""):
                with self.assertRaises(RuntimeError):
                    GetGoldPriceTask.run()
                self.get.assert_not_called()
            self.assertTrue(FetchAndStoreGoldPriceService())
            for status in (301, 401, 429, 500):
                self.get.return_value.status_code = status
                self.assertFalse(FetchAndStoreGoldPriceService())
            self.get.return_value.status_code = 200
            self.get.return_value.json.side_effect = ValueError("test-only")
            self.assertFalse(FetchAndStoreGoldPriceService())
            self.get.side_effect = requests.Timeout("test-only")
            self.assertFalse(FetchAndStoreGoldPriceService())
        self.assertNotIn("test-only", str(logs.output))
        self.assertEqual(GetLatestGoldPriceService(), 1000000)
        self.assertEqual(GoldPrice.objects.count(), 1)
