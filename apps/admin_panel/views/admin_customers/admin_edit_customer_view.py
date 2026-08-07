from django.shortcuts import render, redirect
from django.contrib import messages
from admin_panel import forms
from customers import services as customers_services
from accounts import services as accounts_services

def AdminEditCustomerView(request, customer_id: int):
    """
    ویوی مدیریت جهت نمایش و ویرایش اطلاعات تکمیلی و مالی مشتری
    """
    customer = customers_services.GetCustomerDitailByIdService(customer_id=customer_id)

    if request.method == 'POST':
        form = forms.AdminCustomerForm(request.POST, request.FILES, instance=customer)
        if form.is_valid():
            cleaned_data = form.cleaned_data
            national_card_image = request.FILES.get('national_card_image') if 'national_card_image' in request.FILES else None

            updated_customer = accounts_services.UpdateCustomerService(
                customer_id=customer.id,
                first_name=cleaned_data['first_name'],
                last_name=cleaned_data['last_name'],
                national_code=cleaned_data['national_code'],
                account_number=cleaned_data['account_number'],
                card_number=cleaned_data['card_number'],
                national_card_image=national_card_image
            )

            messages.success(request, f"اطلاعات تکمیلی مشتری «{updated_customer.full_name}» با موفقیت به‌روزرسانی شد.")
            return redirect('admin_panel:edit_customer', customer_id=customer.id)
    else:
        form = forms.AdminCustomerForm(instance=customer)

    context = {
        'form': form,
        'customer': customer,
        'title_page': f'ویرایش اطلاعات مشتری: {customer.full_name}'
    }
    return render(request, 'admin_panel/admin_customers/admin_edit_customer.html', context)