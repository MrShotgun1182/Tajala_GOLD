from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from customers import services as customers_services
from gold.services import GetLatestGoldPriceService
from orders import services as orders_services
from transactions import services as transactions_services


@login_required(login_url='accounts:login')
def CustomerDashboardView(request):
    customer_id = request.user.customer_profile.id
    gold_balance = transactions_services.GetUserGoldBalanceService(customer_id)
    gold_price_per_gram = GetLatestGoldPriceService()
    toman_balance = gold_balance * gold_price_per_gram if gold_price_per_gram else None

    context = {
        'gold_balance': gold_balance,
        'gold_price_per_gram': gold_price_per_gram,
        'toman_balance': toman_balance,
        'goals': customers_services.GetCustomerGoalsService(customer_user=request.user),
        'orders': orders_services.GetCustomerOrdersService(customer_id=customer_id),
    }
    return render(request, 'customers/customer_dashboard.html', context=context)
