from django.urls import path
from django.contrib.admin.views.decorators import staff_member_required
from admin_panel import views

app_name = 'admin_panel'

urlpatterns = [
    path('dashboard/', views.AdminDashboardView, name='admin_dashboard'),
    path('transactions_history/', views.AdminTransactionHistoryView, name='transactions_history'),
    path('products_list/', views.AdminProductListView, name='products_list'),
    path('create_gold_transaction/', views.GoldTransactionView, name='create_gold_transaction'),
    path('api/search/', views.AdminCustomerSearchApi, name='search_api'),
    path('create_product/', views.AdminCreateProductView, name='create_product'),
    path('gold_calculate/', views.AdminGoldCalculateView, name='gold_calculate'),
    path('customer_list/', views.AdminCustomerListView, name='customer_list'),
    path('orders/', views.AdminOrdersListView, name='admin_orders_list'),
]

for pattern in urlpatterns:
    if hasattr(pattern, 'callback') and pattern.callback:
        pattern.callback = staff_member_required(pattern.callback)