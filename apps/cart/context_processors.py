from apps.cart.models import Cart


def cart_summary(request):
    cart = None
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).prefetch_related("items__product").first()
    elif request.session.session_key:
        cart = (
            Cart.objects.filter(session_key=request.session.session_key, user=None)
            .prefetch_related("items__product")
            .first()
        )
    return {
        "cart_item_count": cart.total_items if cart else 0,
    }
