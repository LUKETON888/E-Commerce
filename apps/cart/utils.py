from apps.cart.models import Cart, CartItem


def get_or_create_cart(request) -> Cart:
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def merge_session_cart_into_user_cart(session_key: str, user) -> None:
    if not session_key or not user or not user.is_authenticated:
        return
    session_cart = Cart.objects.filter(session_key=session_key, user=None).first()
    if not session_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for item in session_cart.items.select_related("product"):
        existing = CartItem.objects.filter(cart=user_cart, product=item.product).first()
        if existing:
            new_qty = min(existing.quantity + item.quantity, item.product.stock)
            if new_qty > 0:
                existing.quantity = new_qty
                existing.save(update_fields=["quantity"])
        elif item.product.stock > 0:
            CartItem.objects.create(
                cart=user_cart,
                product=item.product,
                quantity=min(item.quantity, item.product.stock),
            )
    session_cart.delete()
