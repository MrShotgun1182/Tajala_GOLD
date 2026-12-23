from celery import shared_task

from gold.services import FetchAndStoreGoldPriceService


@shared_task(name="apps.gold.tasks.get_gold_price_task.GetGoldPriceTask")
def GetGoldPriceTask():
    if not FetchAndStoreGoldPriceService():
        raise RuntimeError("No valid gold rate received")
    return True
