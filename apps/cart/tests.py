from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from apps.cart.models import CartItem
from apps.products.models import Category, Product


class ShoppingCartTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name="Gadgets", slug="gadgets")
        self.product = Product.objects.create(
            category=cat,
            name="USB-C Hub",
            sku="HUB-01",
            description="7-in-1 hub",
            price=Decimal("1200.00"),
            stock=3,
        )

    def test_add_update_remove_and_stock_limit(self):
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 2})
        item = CartItem.objects.get(product=self.product)
        self.assertEqual(item.quantity, 2)

        # Attempt to update beyond available stock (3)
        self.client.post(reverse("cart:update", args=[item.pk]), {"quantity": 10})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)

        # Valid update
        self.client.post(reverse("cart:update", args=[item.pk]), {"quantity": 3})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 3)

        # Remove item
        self.client.post(reverse("cart:remove", args=[item.pk]))
        self.assertEqual(CartItem.objects.count(), 0)
