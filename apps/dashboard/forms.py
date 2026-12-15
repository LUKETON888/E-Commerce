from django import forms
from apps.orders.models import Order
from apps.products.models import Category, Product


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "slug", "description", "is_active")


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "category",
            "name",
            "slug",
            "sku",
            "short_description",
            "description",
            "price",
            "stock",
            "image",
            "rating",
            "is_active",
            "is_featured",
        )


class OrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ("status",)
