from django import forms
from django.core.exceptions import ValidationError
from customers import models

class AdminCustomerForm(forms.ModelForm):
    class Meta:
        model = models.CustomerModel
        fields = [
            'first_name',
            'last_name',
            'national_code',
            'account_number',
            'card_number',
            'national_card_image',
        ]

    def clean_national_code(self):
        """
        اعتبارسنجی یکتایی و ۱۰ رقمی بودن کد ملی
        """
        national_code = self.cleaned_data.get('national_code')
        if national_code:
            national_code = national_code.strip()
            if len(national_code) != 10 or not national_code.isdigit():
                raise ValidationError("کد ملی باید یک عدد ۱۰ رقمی معتبر باشد.")
            
            # بررسی عدم تکراری بودن کد ملی برای سایر کاربران
            qs = models.CustomerModel.objects.filter(national_code=national_code)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError("این کد ملی قبلاً برای مشتری دیگری در سیستم ثبت شده است.")
        return national_code

    def clean_card_number(self):
        """
        اعتبارسنجی ۱۶ رقمی بودن شماره کارت بانکی
        """
        card_number = self.cleaned_data.get('card_number')
        if card_number:
            card_number = card_number.strip()
            if len(card_number) != 16 or not card_number.isdigit():
                raise ValidationError("شماره کارت بانکی باید ۱۶ رقم عددی باشد.")
        return card_number