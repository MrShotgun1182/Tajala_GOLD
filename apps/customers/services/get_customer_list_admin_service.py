from decimal import Decimal
from django.db.models import Q, Sum, Max
from django.db.models.functions import Coalesce
from django.core.paginator import Paginator
from customers import models

def GetCustomerListAdminService(request):
    """
    سرویس اصلی دریافت و پردازش لیست مشتریان برای پنل مدیریت
    """
    search_query = request.GET.get('q', '').strip()
    page_number = request.GET.get('page', 1)

    # کوئری پایه: دریافت مشتریان به همراه مشخصات کاربر متصل[cite: 6, 7]
    customers_qs = models.CustomerModel.objects.select_related('user').all()

    # اعمال فیلتر جستجو بر اساس نام، نام خانوادگی، شماره تماس و کد ملی[cite: 6, 7]
    if search_query:
        customers_qs = customers_qs.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(user__phone_number__icontains=search_query) |
            Q(national_code__icontains=search_query)
        )

    # محاسبه مجموع واریزها، برداشت‌ها و آخرین تاریخ تراکنش غیرحذف شده[cite: 4]
    deposit_sum = Sum(
        'gold_transactions__gold_weight',
        filter=Q(gold_transactions__transaction_type='DEPOSIT', gold_transactions__deleted_at__isnull=True)
    )
    withdrawal_sum = Sum(
        'gold_transactions__gold_weight',
        filter=Q(gold_transactions__transaction_type='WITHDRAWAL', gold_transactions__deleted_at__isnull=True)
    )

    customers_qs = customers_qs.annotate(
        total_deposit=Coalesce(deposit_sum, Decimal('0.0000')),
        total_withdrawal=Coalesce(withdrawal_sum, Decimal('0.0000')),
        last_transaction_date=Max(
            'gold_transactions__created_at',
            filter=Q(gold_transactions__deleted_at__isnull=True)
        )
    ).order_by('-created_at')

    # محاسبات آماری کلی (قبل از صفحه‌بندی)
    all_customers = models.CustomerModel.objects.select_related('user').all()
    total_users_count = all_customers.count()
    
    complete_accounts_count = 0
    initial_accounts_count = 0
    incomplete_accounts_count = 0

    # ارزیابی وضعیت حساب‌ها بر اساس فیلدهای موجود در پروفایل
    for customer in all_customers:
        status = _determine_account_status(customer)
        if status == 'COMPLETE':
            complete_accounts_count += 1
        elif status == 'INITIAL':
            initial_accounts_count += 1
        else:
            incomplete_accounts_count += 1

    # پردازش داده‌های هر مشتری برای نمایش در جدول
    processed_customers = []
    for customer in customers_qs:
        gold_balance = customer.total_deposit - customer.total_withdrawal
        account_status = _determine_account_status(customer)
        
        processed_customers.append({
            'id': customer.id,
            'full_name': customer.full_name or customer.user.phone_number,
            'first_letter': (customer.first_name[0] if customer.first_name else customer.user.phone_number[0]).upper(),
            'gold_balance': gold_balance,
            'last_transaction': customer.last_transaction_date,
            'status': account_status,
        })

    # صفحه‌بندی نتایج (۱۰ مورد در هر صفحه)
    paginator = Paginator(processed_customers, 10)
    page_obj = paginator.get_page(page_number)

    return {
        'customers': page_obj,
        'search_query': search_query,
        'stats': {
            'total_users': total_users_count,
            'complete_accounts': complete_accounts_count,
            'initial_accounts': initial_accounts_count,
            'incomplete_accounts': incomplete_accounts_count,
        }
    }


def _determine_account_status(customer: models.CustomerModel) -> str:
    """
    تابع کمکی جهت تشخیص وضعیت حساب کاربر بر اساس تکمیل اطلاعات پروفایل
    - COMPLETE: کد ملی، شماره کارت/حساب و تصویر کارت ملی موجود باشد
    - INITIAL: نام و کد ملی ثبت شده ولی کارت بانکی یا تصویر مدرک ندارد
    - INCOMPLETE: اطلاعات پایه مانند کد ملی یا نام ثبت نشده است
    """
    has_name = bool(customer.first_name and customer.last_name)
    has_national_code = bool(customer.national_code)
    has_bank_info = bool(customer.card_number or customer.account_number)
    has_id_card_img = bool(customer.national_card_image)

    if has_name and has_national_code and has_bank_info and has_id_card_img:
        return 'COMPLETE'
    elif has_name and has_national_code:
        return 'INITIAL'
    else:
        return 'INCOMPLETE'