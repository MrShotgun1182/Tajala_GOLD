from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from categorys.models import ProductCategoryModel
from gold.models import GoldPrice
from products.models import ProductModel


class AdminProductCardTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create(is_staff=True, phone_number="09120000000"))
        self.url = reverse("admin_panel:products_list")
        self.category = ProductCategoryModel.objects.create(title="انگشتر", slug="ring")
        self.product = ProductModel.objects.create(
            category=self.category, title="انگشتر طلا", weight=Decimal("0.400"),
            image="products/main.jpg", wage_percent=10, profit_percent=5, tax_percent=9, other_costs=100,
        )
        self.product.variants.create(weight="0.200", stock=0)
        self.product.variants.create(weight="0.300", stock=1)
        self.product.variants.create(weight="0.400", stock=2)

    @patch("requests.get", side_effect=AssertionError("unexpected outgoing request"))
    def test_gallery_and_lowest_available_price(self, get):
        GoldPrice.objects.create(price=1000000, published_at=timezone.now())
        self.product.images.create(image="products/side.jpg")
        self.product.images.create(image="products/back.jpg")
        response = self.client.get(self.url)
        html = response.content.decode()
        self.assertLess(html.index("main.jpg"), html.index("side.jpg"))
        self.assertLess(html.index("side.jpg"), html.index("back.jpg"))
        self.assertContains(response, 'aria-label="تصویر بعدی"', count=1)
        self.assertContains(response, "از ۳۵۰,۷۸۵ تومان")
        self.assertContains(response, "اجرت ۱۰٪")
        self.product.variants.filter(weight="0.300").update(stock=0)
        self.assertContains(self.client.get(self.url), "<strong>۴۶۷,۶۸۰ تومان</strong>")
        self.product.variants.update(stock=0)
        response = self.client.get(self.url)
        self.assertContains(response, "ناموجود")
        self.assertContains(response, "از ۲۳۳,۸۹۰ تومان")
        get.assert_not_called()

    def test_single_and_missing_photos_and_expired_price(self):
        GoldPrice.objects.create(price=1000000, published_at=timezone.now() - timedelta(days=1))
        response = self.client.get(self.url)
        self.assertContains(response, "قیمت در دسترس نیست")
        self.assertNotContains(response, "data-step=")
        ProductModel.objects.filter(pk=self.product.pk).update(image="")
        self.assertContains(self.client.get(self.url), "بدون تصویر")
        self.product.images.create(image="products/only.jpg")
        response = self.client.get(self.url)
        self.assertContains(response, "only.jpg")
        self.assertNotContains(response, "data-step=")

    def test_query_count_does_not_grow_per_card(self):
        with CaptureQueriesContext(connection) as initial:
            self.client.get(self.url)
        for i in range(3):
            product = ProductModel.objects.create(category=self.category, title=f"حلقه {i}", weight=1)
            product.images.create(image="products/test.jpg")
            product.variants.create(weight=1, stock=2)
        with self.assertNumQueries(len(initial)):
            self.client.get(self.url)
