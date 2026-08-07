from django.urls import path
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
    path('edit_product/<str:slug>/', views.AdminEditProductView, name='edit_product'),
    path('delete_product/<str:slug>/', views.AdminDeleteProductView, name='delete_product'),
    path('edit_customer/<int:customer_id>/', views.AdminEditCustomerView, name='edit_customer'),
]