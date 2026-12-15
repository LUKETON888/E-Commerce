from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from apps.orders.models import Order
from apps.products.models import Category, Product

User = get_user_model()


class CheckoutAndOrderAuthorizationTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username="u1", email="u1@example.com", password="Password123!")
        self.user2 = User.objects.create_user(username="u2", email="u2@example.com", password="Password123!")
        cat = Category.objects.create(name="Tech", slug="tech")
        self.product = Product.objects.create(
            category=cat,
            name="Mechanical Keyboard",
            sku="KB-01",
            description="Tactile keyboard",
            price=Decimal("1500.00"),
            stock=5,
        )

    def test_checkout_creates_order_and_decrements_stock(self):
        self.client.login(username="u1", password="Password123!")
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 2})

        res = self.client.post(
            reverse("orders:checkout"),
            {
                "shipping_full_name": "User One",
                "shipping_phone": "9999999999",
                "shipping_address_line1": "123 Cloud St",
                "shipping_city": "Bengaluru",
                "shipping_state": "KA",
                "shipping_postal_code": "560001",
                "shipping_country": "India",
                "payment_provider": "mock",
            },
        )
        order = Order.objects.get(user=self.user1)
        self.assertRedirects(res, reverse("payments:process", args=[order.order_number]))
        self.assertEqual(order.subtotal, Decimal("3000.00"))
        self.assertEqual(order.total_amount, Decimal("3000.00"))  # Free shipping >= 999

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        # User 2 must NOT be able to view User 1's order
        self.client.logout()
        self.client.login(username="u2", password="Password123!")
        forbidden_res = self.client.get(reverse("orders:detail", args=[order.order_number]))
        self.assertEqual(forbidden_res.status_code, 404)
