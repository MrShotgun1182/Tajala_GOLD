from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from transactions import services as transactions_services
from customers import services as customers_services
from orders import services as orders_services

@login_required(login_url='accounts:login')
def CustomerDashboardView(request):
    user_id = request.user.id
    customer_id = request.user.customer_profile.id
    
    gold_balance = transactions_services.GetUserGoldBalanceService(user_id)
    goals = customers_services.GetCustomerGoalsService(customer_user=request.user)
    orders = orders_services.GetCustomerOrdersService(customer_id=customer_id)
    gold_price_per_gram = 16000000
    
    context = {
        'gold_balance': gold_balance,
        'goals': goals, 
        'orders': orders,
    }
    return render(request, 'customers/customer_dashboard.html', context=context)