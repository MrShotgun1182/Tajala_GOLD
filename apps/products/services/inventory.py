def save_inventory(product, inventory):
    """Call inside the product transaction, after locking existing variants on edit."""
    product.variants.exclude(weight__in=inventory).delete()
    for weight, stock in inventory.items():
        product.variants.update_or_create(weight=weight, defaults={"stock": stock})
