from typing import Tuple
from django.db.models import ProtectedError
from products import services

def DeleteProductBySlugService(slug: str) -> Tuple[bool, str]:
    """
    سرویس حذف محصول با بررسی خطای وابستگی به سفارشات ثبت‌شده
    """
    try:
        product = services.GetProductForAdminService(slug=slug)
        title = product.title
        product.delete()
        return True, f"محصول «{title}» با موفقیت حذف شد."
    except ProtectedError:
        return False, "امکان حذف این محصول به دلیل وجود سفارش‌های ثبت‌شده مرتبط با آن وجود ندارد. در صورت نیاز می‌توانید آن را غیرفعال کنید."
    except Exception as e:
        return False, f"خطایی در حذف محصول رخ داد: {str(e)}"