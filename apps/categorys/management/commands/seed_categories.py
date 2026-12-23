from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from categorys.models import ProductCategoryModel


CATEGORY_TITLES = (
    "انگشتر", "دستبند", "گردنبند", "گوشواره", "النگو",
    "زنجیر", "آویز", "پابند", "نیم‌ست", "سرویس طلا",
)


class Command(BaseCommand):
    help = "افزودن دسته‌بندی‌های پیش‌فرض ویترین بدون تغییر دسته‌بندی‌های موجود"

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for title in CATEGORY_TITLES:
            slug = slugify(title.replace("\u200c", " "), allow_unicode=True)
            if ProductCategoryModel.objects.filter(title=title).exists():
                continue
            category, added = ProductCategoryModel.objects.get_or_create(
                slug=slug, defaults={"title": title}
            )
            if added:
                created += 1
            elif category.title != title:
                self.stderr.write(self.style.WARNING(
                    f"دسته «{title}» اضافه نشد. اسلاگ «{slug}» متعلق به «{category.title}» است."
                ))

        self.stdout.write(f"ایجاد شد: {created} | بدون تغییر: {len(CATEGORY_TITLES) - created}")
