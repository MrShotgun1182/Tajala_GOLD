from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from categorys.models import ProductCategoryModel
from products.models import ProductModel


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class ProductSlugTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = ProductCategoryModel.objects.create(title="طلا", slug="gold")

    def create_product(self, title):
        return ProductModel.objects.create(
            category=self.category, title=title, weight=1, image="products/test.png"
        )

    def test_duplicate_persian_titles_and_existing_suffix(self):
        self.create_product("حلقه طلا")
        self.create_product("حلقه طلا 2")
        self.assertEqual(self.create_product("حلقه‌طلا!").slug, "حلقه-طلا-3")

    def test_empty_slug_fallback(self):
        self.assertEqual(self.create_product("!!!").slug, "product")
        self.assertEqual(self.create_product("💍").slug, "product-2")

    def test_normalized_slug_fits_field_with_suffix(self):
        title = "ﬃ" * 200
        first = self.create_product(title)
        second = self.create_product(title)
        self.assertEqual(len(first.slug), 250)
        self.assertEqual(second.slug, first.slug[:248] + "-2")

    def test_admin_create_and_edit_preserve_link(self):
        staff = get_user_model().objects.create(phone_number="09120000000", is_staff=True)
        self.client.force_login(staff)
        data = dict(category=self.category.pk, title="انگشتر طلا", weight="1", stock=2, extra_weight=["0.2", "0.3"], extra_stock=[0, 3],
                    profit_percent=0, wage_percent=0, other_costs=0, tax_percent=0)
        image = BytesIO()
        Image.new("RGB", (1, 1)).save(image, "PNG")
        upload = SimpleUploadedFile("ring.png", image.getvalue(), "image/png")
        url = reverse("admin_panel:create_product")
        self.assertNotContains(self.client.get(url), 'name="slug"')
        response = self.client.post(url, {**data, "image": upload})
        self.assertRedirects(response, url, fetch_redirect_response=False)
        product = ProductModel.objects.get()
        self.assertEqual(product.slug, "انگشتر-طلا")

        ProductModel.objects.filter(pk=product.pk).update(slug="legacy-ring")
        url = reverse("admin_panel:edit_product", args=["legacy-ring"])
        self.assertNotContains(self.client.get(url), 'name="slug"')
        data["inventory_version"] = self.client.get(url).context["form"].initial["inventory_version"]
        self.assertEqual(list(product.variants.values_list("stock", flat=True)), [0, 3, 2])
        data["stock"] = 4
        response = self.client.post(url, {**data, "title": "حلقه", "slug": "override"})
        self.assertRedirects(response, url, fetch_redirect_response=False)
        product.refresh_from_db()
        self.assertEqual(product.title, "حلقه")
        self.assertEqual(product.available_stock, 7)
        self.assertEqual(product.slug, "legacy-ring")
