from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from categorys.models import ProductCategoryModel
from customers.models import CustomerModel
from gold.models import GoldPrice
from orders.models import OrderModel
from orders.services import (
    CancelCustomerOrderService, ChangeOrderStatusService, CreateOrderService, OrderError,
)
from products.models import ProductModel


class InventoryFixture:
    def setUp(self):
        self.user = get_user_model().objects.create(phone_number="09120000000", username="buyer")
        self.customer = CustomerModel.objects.create(user=self.user, first_name="سارا", last_name="علی")
        category = ProductCategoryModel.objects.create(title="طلا", slug="gold")
        self.product = ProductModel.objects.create(
            category=category, title="انگشتر", weight=Decimal("0.200"), image="test.png",
            wage_percent=10, profit_percent=5, tax_percent=9, other_costs=100,
        )
        self.small = self.product.variants.create(weight=Decimal("0.200"), stock=1)
        self.large = self.product.variants.create(weight=Decimal("0.400"), stock=2)
        GoldPrice.objects.create(published_at=timezone.now(), price=Decimal("1000000.50"))
        self.url = reverse("customers:order_checkout", args=[self.product.slug])

    def buy(self, quantity=1):
        return CreateOrderService(self.customer, self.product, self.large.pk, quantity)


class InventoryTests(InventoryFixture, TestCase):
    def test_checkout_and_snapshot(self):
        self.client.force_login(self.user)
        detail = reverse("customers:product_detail", args=[self.product.slug])
        response = self.client.get(detail, {"variant": self.large.pk})
        self.assertEqual(response.context["price_data"]["raw_gold_price"], 400000)
        data = {"variant": self.large.pk, "quantity": 2}
        quote = self.client.get(self.url, data).context["price_breakdown"]
        self.assertEqual(quote["total_price"], 935360)
        data["quoted_total"] = str(quote["total_price"])
        response = self.client.post(self.url, {**data, "weight": 1, "price": 1})
        order = OrderModel.objects.get()
        self.assertRedirects(response, reverse("customers:order_success", args=[order.pk]))
        self.assertEqual(order.weight, self.large.weight)
        self.assertEqual(order.quantity, 2)
        self.assertEqual(order.gold_price_per_gram, Decimal("1000000.50"))
        GoldPrice.objects.create(published_at=timezone.now(), price=1)
        ProductModel.objects.update(wage_percent=0)
        order.refresh_from_db()
        self.assertEqual(order.total_price, quote["total_price"])
        self.assertEqual(self.client.get(reverse("customers:order_detail", args=[order.pk])).status_code, 200)
        self.client.post(self.url, data)
        self.assertEqual(OrderModel.objects.count(), 1)
        self.assertEqual(self.product.available_stock, 1)
        self.assertContains(self.client.get(detail), "ناموجود")

    def test_single_weight_url_and_stale_price(self):
        self.large.delete()
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        total = str(response.context["price_breakdown"]["total_price"])
        self.assertContains(response, f'name="quoted_total" value="{total}"')
        GoldPrice.objects.create(published_at=timezone.now(), price=1200000)
        self.client.post(self.url, {"quantity": 1, "variant": self.small.pk, "quoted_total": total})
        self.assertFalse(OrderModel.objects.exists())
        self.assertEqual(self.product.available_stock, 1)
        CreateOrderService(self.customer, self.product, self.small.pk)
        detail = reverse("customers:product_detail", args=[self.product.slug])
        self.assertNotContains(self.client.get(detail), 'name="quantity"')

    def test_stale_admin_form_and_invalid_rows(self):
        staff = get_user_model().objects.create(phone_number="09120000001", username="admin", is_staff=True)
        self.client.force_login(staff)
        url = reverse("admin_panel:edit_product", args=[self.product.slug])
        data = dict(category=self.product.category_id, title=self.product.title, weight="0.200",
                    stock=1, extra_weight=["0.400"], extra_stock=[2], is_active="on",
                    inventory_version=self.client.get(url).context["form"].initial["inventory_version"],
                    wage_percent=10, profit_percent=5, tax_percent=9, other_costs=100)
        for override in ({"extra_weight": ["0.2"]}, {"extra_stock": [-1]}, {"stock": "1.5"},
                         {"extra_weight": ["0.0001"]}, {"extra_weight": ["0"]}):
            self.assertTrue(self.client.post(url, {**data, **override}).context["form"].errors)
        self.buy()
        self.assertContains(self.client.post(url, data), "موجودی تغییر کرده")
        data["inventory_version"] = self.client.get(url).context["form"].initial["inventory_version"]
        data["extra_weight"] = ["0.3"]
        self.assertContains(self.client.post(url, data), "سابقه سفارش دارد")
        self.assertEqual(self.product.available_stock, 2)

    def test_invalid_quantity_other_product_and_missing_rate(self):
        self.client.force_login(self.user)
        other = ProductModel.objects.create(title="دوم", category=self.product.category, weight=1)
        variant = other.variants.create(weight=1, stock=10)
        for value in (0, -1, "1.5", 3, "", 10**30):
            self.client.post(self.url, {"variant": self.large.pk, "quantity": value})
        self.client.post(self.url, {"variant": variant.pk, "quantity": 1})
        self.client.post(self.url, {"quantity": 1})
        GoldPrice.objects.all().delete()
        with self.assertRaises(OrderError):
            self.buy()
        self.assertFalse(OrderModel.objects.exists())
        self.assertEqual(self.product.available_stock, 3)
        self.assertEqual(other.available_stock, 10)

    def test_cancel_only_once_and_only_by_owner(self):
        order = self.buy(2)
        self.assertFalse(CancelCustomerOrderService(self.customer.pk + 1, order.pk)[0])
        self.assertEqual(self.product.available_stock, 1)
        self.assertTrue(CancelCustomerOrderService(self.customer.pk, order.pk)[0])
        self.assertFalse(CancelCustomerOrderService(self.customer.pk, order.pk)[0])
        self.assertFalse(ChangeOrderStatusService(order.pk, "APPROVED")[0])
        self.assertEqual(self.product.available_stock, 3)

    def test_staff_status_and_rejection(self):
        order = self.buy()
        staff = get_user_model().objects.create(phone_number="09120000001", username="admin", is_staff=True)
        self.client.force_login(staff)
        url = reverse("admin_panel:admin_orders_list")
        self.assertRedirects(self.client.post(url, {"order_id": order.pk, "status": "APPROVED"}), url)
        self.assertFalse(CancelCustomerOrderService(self.customer.pk, order.pk)[0])
        self.assertEqual(self.product.available_stock, 2)
        for _ in range(2):
            self.client.post(url, {"order_id": order.pk, "status": "REJECTED"})
        self.assertEqual(self.product.available_stock, 3)

    def test_old_orders_never_restock(self):
        old = OrderModel.objects.create(customer=self.customer, product=self.product,
                                        weight=self.small.weight, gold_price_per_gram=1000)
        self.assertTrue(CancelCustomerOrderService(self.customer.pk, old.pk)[0])
        self.assertEqual(self.product.available_stock, 3)


@skipUnlessDBFeature("has_select_for_update")
class ConcurrentStockTests(InventoryFixture, TransactionTestCase):
    def race(self, action):
        barrier = Barrier(2)

        def worker():
            try:
                barrier.wait(timeout=10)
                return action()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            self.assertCountEqual([future.result(timeout=20) for future in futures], [True, False])

    def test_last_piece_and_concurrent_cancellation(self):
        def purchase():
            try:
                CreateOrderService(self.customer, self.product, self.small.pk)
                return True
            except OrderError:
                return False

        self.race(purchase)
        self.small.refresh_from_db()
        self.assertEqual(self.small.stock, 0)
        order = OrderModel.objects.get()
        self.race(lambda: CancelCustomerOrderService(self.customer.pk, order.pk)[0])
        self.small.refresh_from_db()
        self.assertEqual(self.small.stock, 1)


class InventoryMigrationTests(TransactionTestCase):
    def test_existing_product_and_order(self):
        before = [("products", "0003_automatic_product_slug"), ("orders", "0001_initial")]
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        try:
            old = executor.migrate(before).apps
            user = old.get_model("accounts", "UserModel").objects.create(
                username="legacy", phone_number="09120000000"
            )
            customer = old.get_model("customers", "CustomerModel").objects.create(user=user)
            category = old.get_model("categorys", "ProductCategoryModel").objects.create(
                title="طلا", slug="gold"
            )
            product = old.get_model("products", "ProductModel").objects.create(
                category=category, title="انگشتر", slug="legacy-link", weight=Decimal("0.300")
            )
            old.get_model("orders", "OrderModel").objects.create(
                product=product, customer=customer, weight=Decimal("0.250"), gold_price_per_gram=10000
            )
        finally:
            MigrationExecutor(connection).migrate(latest)
        current = ProductModel.objects.get(slug="legacy-link")
        self.assertEqual(current.variants.get().weight, Decimal("0.300"))
        self.assertEqual(current.available_stock, 0)
        order = OrderModel.objects.get()
        self.assertEqual(order.weight, Decimal("0.250"))
        self.assertEqual(order.total_price, 2500)
        self.assertEqual(order.quantity, 1)
        self.assertIsNone(order.variant_id)
