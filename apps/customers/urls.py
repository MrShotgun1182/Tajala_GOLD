from django.urls import path
from customers import views

app_name = 'customers'

urlpatterns = [
    path('', views.CustomerDashboardView, name='customer_dashboard'),
    path('gold_calculate/', views.CustomerGoldCalculateView, name='gold_calculate'),
    path('showcase/', views.CustomerShowcaseView, name='showcase'),
    path('product/<slug:slug>/', views.ProductDetailView, name='product_detail'),
    path('product/<slug:slug>/toggle-goal/', views.ToggleGoalView, name='toggle_goal'),
    path('transactions_history/', views.CustomerTransactionsHistoryView, name='transactions_history'),
    path('product/<slug:slug>/checkout/', views.CustomerOrderCheckoutView, name='order_checkout'),
    path('orders/success/<int:order_id>/', views.CustomerOrderSuccessView, name='order_success'),
    path('orders/<int:order_id>/', views.CustomerOrderDetailView, name='order_detail'),
    path('orders/<int:order_id>/', views.CustomerOrderDetailView, name='customer_order_detail'),
    path('customer/orders/<int:order_id>/cancel/', views.CancelCustomerOrderView, name='cancel_customer_order'),
]