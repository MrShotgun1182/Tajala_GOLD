from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from admin_panel import forms
from django.db import transaction
from products.models import ProductModel
from products.services.update_product_service import UpdateProductService

@transaction.atomic
def AdminEditProductView(request, slug: str):
    """
    ویوی مدیریت جهت نمایش و پردازش فرم ویرایش محصول
    """
    products = ProductModel.objects.all()
    if request.method == "POST":
        products = products.select_for_update()
    product = get_object_or_404(products, slug=slug)

    if request.method == 'POST':
        form = forms.ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            cleaned_data = form.cleaned_data
            gallery_images = request.FILES.getlist('gallery_images')

            updated_product = UpdateProductService(
                product=product,
                category_id=cleaned_data['category'].id if cleaned_data['category'] else None,
                title=cleaned_data['title'],
                weight=cleaned_data['weight'],
                inventory=cleaned_data['inventory'],
                profit_percent=cleaned_data['profit_percent'],
                wage_percent=cleaned_data['wage_percent'],
                other_costs=cleaned_data['other_costs'],
                tax_percent=cleaned_data['tax_percent'],
                description=cleaned_data['description'],
                is_active=cleaned_data['is_active'],
                image=cleaned_data.get('image') if 'image' in request.FILES else None,
                gallery_images=gallery_images
            )

            messages.success(request, f"محصول «{updated_product.title}» با موفقیت بروزرسانی شد.")
            return redirect('admin_panel:edit_product', slug=updated_product.slug)
    else:
        form = forms.ProductForm(instance=product)

    context = {
        'form': form,
        'product': product,
        'title_page': f'ویرایش محصول: {product.title}'
    }
    return render(request, 'admin_panel/admin_products/admin_edit_product.html', context)