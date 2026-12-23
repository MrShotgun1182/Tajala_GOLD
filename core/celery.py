import os
from celery import Celery
from celery.schedules import crontab

# معرفی فایل تنظیمات جنگو به سلری
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')

# خواندن تنظیمات سلری از داخل settings.py با پیشوند CELERY_
app.config_from_object('django.conf:settings', namespace='CELERY')

# جستجوی خودکار در تمام اپ‌ها برای پیدا کردن تسک‌ها (فایل‌های tasks.py)
app.autodiscover_tasks()

# بررسی محلی هر دقیقه؛ مجوز تماس با سرویس هر شش دقیقه در پایگاه داده صادر می‌شود.
app.conf.beat_schedule = {
    'check-gold-refresh-window': {
        'task': 'apps.gold.tasks.get_gold_price_task.GetGoldPriceTask', # آدرس و نام دقیق با کمل‌کیس
        'schedule': crontab(minute='*'),
    },
}