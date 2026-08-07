from django.shortcuts import redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from products import services

@require_POST
def AdminDeleteProductView(request, slug: str):
    """
    ویوی پردازش درخواست حذف محصول
    """
    success, message = services.DeleteProductBySlugService(slug=slug)
    
    if success:
        messages.success(request, message)
    else:
        messages.error(request, message)
        
    return redirect('admin_panel:products_list')