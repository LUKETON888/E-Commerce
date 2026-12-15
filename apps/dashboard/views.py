from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, ProtectedError, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from apps.dashboard.forms import CategoryForm, OrderStatusForm, ProductForm
from apps.notifications.models import OrderEvent
from apps.notifications.services import record_and_notify_order_event
from apps.orders.models import Order
from apps.products.models import Category, Product

User = get_user_model()


def staff_required(view_func):
    return login_required(
        user_passes_test(lambda u: u.is_active and u.is_staff, login_url="accounts:login")(view_func)
    )


@staff_required
def overview_view(request):
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(is_staff=False).count()
    total_products = Product.objects.count()
    revenue_agg = Order.objects.exclude(status=Order.Status.CANCELLED).aggregate(total=Sum("total_amount"))
    total_revenue = revenue_agg["total"] or Decimal("0.00")
    paid_revenue_agg = Order.objects.filter(
        status__in=[Order.Status.PAID, Order.Status.PROCESSING, Order.Status.SHIPPED, Order.Status.DELIVERED]
    ).aggregate(total=Sum("total_amount"))
    confirmed_revenue = paid_revenue_agg["total"] or Decimal("0.00")

    recent_orders = Order.objects.select_related("user", "payment").order_by("-created_at")[:8]
    low_stock_products = Product.objects.filter(stock__lte=5, is_active=True).order_by("stock")[:6]
    status_breakdown = Order.objects.values("status").annotate(count=Count("id")).order_by("status")

    return render(
        request,
        "dashboard/overview.html",
        {
            "total_orders": total_orders,
            "total_customers": total_customers,
            "total_products": total_products,
            "total_revenue": total_revenue,
            "confirmed_revenue": confirmed_revenue,
            "recent_orders": recent_orders,
            "low_stock_products": low_stock_products,
            "status_breakdown": status_breakdown,
        },
    )


@staff_required
def product_list_view(request):
    products = Product.objects.select_related("category").order_by("-created_at")
    return render(request, "dashboard/products_list.html", {"products": products})


@staff_required
def product_create_view(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Product created successfully.")
            return redirect("dashboard:products")
    else:
        form = ProductForm()
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Add Product"})


@staff_required
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated successfully.")
            return redirect("dashboard:products")
    else:
        form = ProductForm(instance=product)
    return render(request, "dashboard/product_form.html", {"form": form, "title": f"Edit: {product.name}"})


@staff_required
@require_POST
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        product.delete()
        messages.info(request, "Product deleted.")
    except ProtectedError:
        product.is_active = False
        product.save(update_fields=["is_active"])
        messages.warning(request, "Product has existing orders; marked inactive instead of deleting.")
    return redirect("dashboard:products")


@staff_required
@require_POST
def product_inventory_update_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        stock = int(request.POST.get("stock", product.stock))
        if stock < 0:
            raise ValueError
    except ValueError:
        messages.error(request, "Stock must be a non-negative integer.")
        return redirect("dashboard:products")

    product.stock = stock
    product.save(update_fields=["stock", "updated_at"])
    messages.success(request, f"Inventory updated for {product.name}: {stock} units.")
    return redirect("dashboard:products")


@staff_required
def category_list_view(request):
    categories = Category.objects.annotate(product_count=Count("products")).order_by("name")
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
            return redirect("dashboard:categories")
    else:
        form = CategoryForm()
    return render(request, "dashboard/categories.html", {"categories": categories, "form": form})


@staff_required
def category_edit_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect("dashboard:categories")
    else:
        form = CategoryForm(instance=category)
    return render(request, "dashboard/category_form.html", {"form": form, "category": category})


@staff_required
@require_POST
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    try:
        category.delete()
        messages.info(request, "Category deleted.")
    except ProtectedError:
        messages.error(request, "Cannot delete category that still has products.")
    return redirect("dashboard:categories")


@staff_required
def customer_list_view(request):
    customers = (
        User.objects.filter(is_staff=False)
        .annotate(order_count=Count("orders"), total_spent=Sum("orders__total_amount"))
        .order_by("-date_joined")
    )
    return render(request, "dashboard/customers.html", {"customers": customers})


@staff_required
def order_list_view(request):
    status_filter = request.GET.get("status", "").strip()
    orders = Order.objects.select_related("user", "payment").order_by("-created_at")
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(
        request,
        "dashboard/orders_list.html",
        {
            "orders": orders,
            "status_filter": status_filter,
            "status_choices": Order.Status.choices,
        },
    )


@staff_required
def order_detail_view(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related("user", "payment").prefetch_related("items", "events"),
        order_number=order_number,
    )
    if request.method == "POST":
        old_status = order.status
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            updated_order = form.save()
            if updated_order.status != old_status:
                record_and_notify_order_event(
                    order=updated_order,
                    event_type=OrderEvent.EventType.STATUS_UPDATED,
                    message=f"Order status changed from {old_status} to {updated_order.status}.",
                    send_email=True,
                    email_subject=f"Order {updated_order.order_number} Status Update: {updated_order.get_status_display()}",
                )
                messages.success(request, f"Order status updated to {updated_order.get_status_display()}.")
            return redirect("dashboard:order_detail", order_number=order.order_number)
    else:
        form = OrderStatusForm(instance=order)

    return render(
        request,
        "dashboard/order_detail.html",
        {
            "order": order,
            "form": form,
        },
    )
