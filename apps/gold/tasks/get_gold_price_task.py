from celery import shared_task

from gold.services import FetchAndStoreGoldPriceService


@shared_task(name="apps.gold.tasks.get_gold_price_task.GetGoldPriceTask")
def GetGoldPriceTask():
    result = FetchAndStoreGoldPriceService()
    if result is False:
        raise RuntimeError("No valid gold rate received")
    return result
