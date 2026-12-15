from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from apps.cart.utils import get_or_create_cart
from apps.notifications.models import OrderEvent
from apps.notifications.services import record_and_notify_order_event
from apps.orders.forms import CheckoutForm
from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment
from apps.products.models import Product


@login_required
def checkout_view(request):
    cart = get_or_create_cart(request)
    cart_items = list(cart.items.select_related("product"))
    if not cart_items:
        messages.warning(request, "Your shopping cart is empty.")
        return redirect("products:list")

    if request.method == "POST":
        form = CheckoutForm(request.user, request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    product_ids = [item.product_id for item in cart_items]
                    locked_products = {
                        p.pk: p
                        for p in Product.objects.select_for_update().filter(pk__in=product_ids)
                    }

                    subtotal = Decimal("0.00")
                    validated_lines = []

                    for item in cart_items:
                        product = locked_products.get(item.product_id)
                        if not product or not product.is_active:
                            raise ValueError(f"{item.product.name} is no longer available.")
                        if item.quantity > product.stock:
                            raise ValueError(
                                f"Insufficient stock for {product.name}. Only {product.stock} remaining."
                            )
                        line_total = product.price * item.quantity
                        subtotal += line_total
                        validated_lines.append((product, item.quantity, line_total))

                    shipping_cost = Decimal("0.00") if subtotal >= Decimal("999.00") else Decimal("79.00")
                    total_amount = subtotal + shipping_cost

                    order = Order.objects.create(
                        user=request.user,
                        status=Order.Status.PENDING,
                        shipping_full_name=form.cleaned_data["shipping_full_name"],
                        shipping_phone=form.cleaned_data["shipping_phone"],
                        shipping_address_line1=form.cleaned_data["shipping_address_line1"],
                        shipping_address_line2=form.cleaned_data.get("shipping_address_line2", ""),
                        shipping_city=form.cleaned_data["shipping_city"],
                        shipping_state=form.cleaned_data["shipping_state"],
                        shipping_postal_code=form.cleaned_data["shipping_postal_code"],
                        shipping_country=form.cleaned_data.get("shipping_country", "India"),
                        subtotal=subtotal,
                        shipping_cost=shipping_cost,
                        total_amount=total_amount,
                        notes=form.cleaned_data.get("notes", ""),
                    )

                    for product, qty, line_total in validated_lines:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            product_sku=product.sku,
                            unit_price=product.price,
                            quantity=qty,
                            line_total=line_total,
                        )
                        product.stock -= qty
                        product.save(update_fields=["stock", "updated_at"])

                    provider = form.cleaned_data["payment_provider"]
                    Payment.objects.create(
                        order=order,
                        provider=provider,
                        provider_order_id=f"{provider.upper()}-{order.order_number}",
                        amount=total_amount,
                        currency="INR",
                        status=Payment.Status.PENDING,
                    )

                    cart.items.all().delete()

                record_and_notify_order_event(
                    order=order,
                    event_type=OrderEvent.EventType.ORDER_CREATED,
                    message="Order placed and awaiting payment verification.",
                    send_email=False,
                )
                return redirect("payments:process", order_number=order.order_number)

            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("cart:detail")
    else:
        default_addr = request.user.addresses.filter(is_default=True).first()
        form = CheckoutForm(
            request.user,
            initial={"saved_address": default_addr.pk if default_addr else None},
        )

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "cart": cart,
            "items": cart_items,
        },
    )


@login_required
def order_confirmation_view(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related("payment").prefetch_related("items", "events"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "orders/order_confirmation.html", {"order": order})


@login_required
def order_history_view(request):
    orders = (
        Order.objects.filter(user=request.user)
        .select_related("payment")
        .prefetch_related("items")
        .order_by("-created_at")
    )
    return render(request, "orders/order_history.html", {"orders": orders})


@login_required
def order_detail_view(request, order_number):
    # Strictly prevent customers from viewing other customers' orders
    order = get_object_or_404(
        Order.objects.select_related("payment").prefetch_related("items__product", "events"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "orders/order_detail.html", {"order": order})
