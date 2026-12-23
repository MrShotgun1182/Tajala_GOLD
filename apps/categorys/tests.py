from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from categorys.models import ProductCategoryModel


class SeedCategoriesTests(TestCase):
    def test_seed_twice_preserves_rows(self):
        call_command("seed_categories", stdout=StringIO())
        categories = ProductCategoryModel.objects.order_by("pk")
        original = list(categories.values())
        self.assertEqual(len(original), 10)
        self.assertTrue(categories.filter(title="نیم‌ست", slug="نیم-ست").exists())
        call_command("seed_categories", stdout=StringIO())
        self.assertEqual(list(categories.values()), original)

    def test_existing_title_slug_and_custom_category_are_preserved(self):
        for title, slug in [
            ("انگشتر", "rings"), ("مدل قدیمی", "دستبند"), ("سفارشی", "custom")
        ]:
            ProductCategoryModel.objects.create(title=title, slug=slug, image="existing.jpg")
        original = list(ProductCategoryModel.objects.order_by("pk").values())
        warnings = StringIO()
        call_command("seed_categories", stdout=StringIO(), stderr=warnings)
        self.assertIn("دستبند", warnings.getvalue())
        self.assertEqual(ProductCategoryModel.objects.count(), 11)
        self.assertEqual(list(ProductCategoryModel.objects.order_by("pk").values()[:3]), original)
