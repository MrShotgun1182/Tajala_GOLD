from gold.services import GetLatestGoldPriceService


def LatestGoldPrice(request):
    return {"gold_price": GetLatestGoldPriceService()}
