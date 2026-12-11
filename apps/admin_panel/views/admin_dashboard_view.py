from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from customers.models import CustomerModel
from orders.models import OrderModel
from transactions.models import GoldTransactionModel


@login_required
def AdminDashboardView(request):
    layout = request.GET.get('design')
    if layout in ('overview', 'ledger', 'desk'):
        week = [
            ('شنبه', '۲۴', 34), ('یکشنبه', '۳۸', 54), ('دوشنبه', '۳۱', 44),
            ('سه‌شنبه', '۴۶', 65), ('چهارشنبه', '۳۵', 50),
            ('پنجشنبه', '۵۲', 74), ('جمعه', '۲۹', 41),
        ]
        return render(request, 'admin_panel/dashboard_trial.html', {'layout': layout, 'week': week})
    transactions = GoldTransactionModel.objects.filter(deleted_at__isnull=True)
    totals = transactions.aggregate(
        deposits=Sum('gold_weight', filter=Q(transaction_type='DEPOSIT'), default=0),
        withdrawals=Sum('gold_weight', filter=Q(transaction_type='WITHDRAWAL'), default=0),
    )
    today = timezone.localdate()
    dates = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    volumes = dict(transactions.filter(created_at__date__range=(dates[0], today))
                   .annotate(day=TruncDate('created_at')).values('day')
                   .annotate(volume=Sum('gold_weight')).values_list('day', 'volume'))
    signups = dict(CustomerModel.objects.filter(created_at__date__range=(dates[0], today))
                   .annotate(day=TruncDate('created_at')).values('day')
                   .annotate(total=Count('pk')).values_list('day', 'total'))
    peak = max(volumes.values(), default=0) or 1
    week = [(day, volumes.get(day, 0), round(100 * volumes.get(day, 0) / peak),
             signups.get(day, 0)) for day in dates]
    return render(request, 'admin_panel/admin_dashboard.html', {
        'week': week,
        'balance': totals['deposits'] - totals['withdrawals'],
        'customers_count': CustomerModel.objects.filter(user__is_active=True).count(),
        'open_orders': OrderModel.objects.filter(status__in=('PENDING', 'APPROVED', 'PROCESSING', 'READY')).count(),
        'latest': transactions.select_related('customer').order_by('-created_at', '-pk')[:5],
    })
