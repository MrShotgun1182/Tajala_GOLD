import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from datetime import timedelta
from unittest.mock import patch

import requests
from django.db import connections, transaction
from django.test import TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from gold.models import GoldPrice, GoldRefreshGate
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
            "price": 86.74, "price_irt": 100000,
            "updated_at": self.published.isoformat().replace("+00:00", "Z"),
        }
        self.enterContext(patch.dict(os.environ, ARZDIGITAL_API_KEY="test-only"))
        self.get = self.enterContext(patch("gold.services.fetch_and_store_gold_price_service.requests.get"))
        self.get.return_value.status_code = 200
        self.get.return_value.headers = {}
        self.get.return_value.json.return_value = self.envelope(self.payload)

    @staticmethod
    def envelope(item):
        return {"status": "success", "data": {"gold-gerami-18": item}}

    def open_gate(self):
        GoldRefreshGate.objects.update(next_allowed_at=timezone.now() - timedelta(seconds=1))

    def test_rate_display_and_order(self):
        self.assertTrue(GetGoldPriceTask.run())
        self.get.assert_called_once_with(
            "https://api.arzdigital.com/v1/prices", params={"slugs": "gold-gerami-18"},
            headers={"X-API-Key": "test-only"},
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
        self.assertEqual(self.get.call_count, 1)

    def test_duplicate_does_not_extend_validity_or_allow_stale_checkout(self):
        GoldPrice.objects.create(price=888888)
        self.assertIsNone(GetLatestGoldPriceService())
        self.assertTrue(FetchAndStoreGoldPriceService())
        self.open_gate()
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
        invalid = [None, [], {}, {"status": "error"}, {"status": "success", "data": {}},
                   self.envelope(None), self.envelope({"price": 123}), self.envelope({"price_irt": 123})]
        invalid.extend(self.envelope({**self.payload, "price_irt": v}) for v in
                       [0, -1, True, "123", None, 10**9, Decimal("NaN"), Decimal("Infinity")])
        invalid.extend(self.envelope({**self.payload, "updated_at": v}) for v in [
            None, "invalid", "2026-01-01T10:00:00", (timezone.now() + timedelta(minutes=5)).isoformat(),
            (timezone.now() - timedelta(minutes=11)).isoformat(),
        ])
        with self.assertLogs("gold", "WARNING"):
            for value in invalid:
                self.open_gate()
                self.get.return_value.json.return_value = value
                self.assertIs(FetchAndStoreGoldPriceService(), False)
        self.assertFalse(GoldPrice.objects.exists())

    def test_fractional_toman_and_manual_gate(self):
        self.payload["price_irt"] = Decimal("100000.125")
        start = timezone.now()
        self.assertTrue(FetchAndStoreGoldPriceService())
        self.assertEqual(GetLatestGoldPriceService(), Decimal("1000001.25"))
        self.assertGreaterEqual(GoldRefreshGate.objects.get().next_allowed_at,
                                start + timedelta(minutes=6, milliseconds=-2))
        self.assertIsNone(GetGoldPriceTask.run())
        self.assertIsNone(FetchAndStoreGoldPriceService())
        self.get.assert_called_once()

    def test_rate_limit_extends_gate(self):
        self.get.return_value.status_code = 429
        self.get.return_value.headers = {"Retry-After": "3600"}
        start = timezone.now()
        with self.assertLogs("gold", "WARNING"):
            self.assertIs(FetchAndStoreGoldPriceService(), False)
        self.assertGreaterEqual(GoldRefreshGate.objects.get().next_allowed_at, start + timedelta(hours=1))
        self.assertIsNone(GetGoldPriceTask.run())
        self.get.assert_called_once()

    def test_failed_refresh_does_not_leak_key_or_overwrite_last_good_rate(self):
        with self.assertLogs("gold", "WARNING") as logs:
            with patch.dict(os.environ, ARZDIGITAL_API_KEY=""):
                with self.assertRaises(RuntimeError):
                    GetGoldPriceTask.run()
                self.get.assert_not_called()
            self.assertTrue(FetchAndStoreGoldPriceService())
            for status in (301, 401, 429, 500):
                self.open_gate()
                self.get.return_value.status_code = status
                self.assertIs(FetchAndStoreGoldPriceService(), False)
                self.assertIsNone(GetGoldPriceTask.run())
            self.open_gate()
            self.get.return_value.status_code = 200
            self.get.return_value.json.side_effect = ValueError("test-only")
            self.assertIs(FetchAndStoreGoldPriceService(), False)
            self.assertIsNone(FetchAndStoreGoldPriceService())
            self.open_gate()
            self.get.side_effect = requests.Timeout("test-only")
            self.assertIs(FetchAndStoreGoldPriceService(), False)
            self.assertIsNone(FetchAndStoreGoldPriceService())
        self.assertNotIn("test-only", str(logs.output))
        self.assertEqual(GetLatestGoldPriceService(), 1000000)
        self.assertEqual(GoldPrice.objects.count(), 1)


class GateConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    @patch.dict(os.environ, ARZDIGITAL_API_KEY="test-only")
    @patch("gold.services.fetch_and_store_gold_price_service.requests.get")
    def test_concurrent_attempts_and_failure(self, get):
        barrier = Barrier(2)
        get.side_effect = requests.Timeout()

        def run():
            try:
                barrier.wait(timeout=10)
                return FetchAndStoreGoldPriceService()
            finally:
                connections.close_all()

        with self.assertLogs("gold", "WARNING"), ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run) for _ in range(2)]
            self.assertCountEqual([j.result(timeout=15) for j in jobs], [None, False])
        get.assert_called_once()
        self.assertIsNone(FetchAndStoreGoldPriceService())
        with transaction.atomic(), self.assertRaises(RuntimeError):
            FetchAndStoreGoldPriceService()
        get.assert_called_once()
