from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from apps.cart.models import CartItem
from apps.cart.utils import get_or_create_cart
from apps.products.models import Product


def cart_detail_view(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related("product", "product__category")
    return render(
        request,
        "cart/cart_detail.html",
        {
            "cart": cart,
            "items": items,
        },
    )


@require_POST
def cart_add_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(request, "Quantity must be at least 1.")
        return redirect(product.get_absolute_url())

    if product.stock < 1:
        messages.error(request, f"{product.name} is currently out of stock.")
        return redirect(product.get_absolute_url())

    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={"quantity": min(quantity, product.stock)},
    )
    if not created:
        desired_qty = item.quantity + quantity
        if desired_qty > product.stock:
            item.quantity = product.stock
            item.save(update_fields=["quantity"])
            messages.warning(
                request,
                f"Only {product.stock} unit(s) of {product.name} are available. Cart updated to max stock.",
            )
            return redirect("cart:detail")
        item.quantity = desired_qty
        item.save(update_fields=["quantity"])

    messages.success(request, f"Added {product.name} to your cart.")
    return redirect("cart:detail")


@require_POST
def cart_update_view(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        messages.error(request, "Invalid quantity.")
        return redirect("cart:detail")

    if quantity <= 0:
        item.delete()
        messages.info(request, f"Removed {item.product.name} from your cart.")
        return redirect("cart:detail")

    if quantity > item.product.stock:
        messages.error(
            request,
            f"Only {item.product.stock} unit(s) of {item.product.name} available in stock.",
        )
        return redirect("cart:detail")

    item.quantity = quantity
    item.save(update_fields=["quantity"])
    messages.success(request, f"Updated quantity for {item.product.name}.")
    return redirect("cart:detail")


@require_POST
def cart_remove_view(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    name = item.product.name
    item.delete()
    messages.info(request, f"Removed {name} from your cart.")
    return redirect("cart:detail")
