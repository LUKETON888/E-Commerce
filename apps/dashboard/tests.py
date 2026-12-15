from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from apps.products.models import Category, Product

User = get_user_model()


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(username="cust", password="Password123!", is_staff=False)
        self.staff = User.objects.create_user(username="admin_staff", password="Password123!", is_staff=True)
        self.cat = Category.objects.create(name="Audio", slug="audio")
        self.product = Product.objects.create(
            category=self.cat,
            name="Studio Mic",
            sku="MIC-01",
            description="Condenser microphone",
            price=Decimal("3500.00"),
            stock=10,
        )

    def test_non_staff_cannot_access_dashboard(self):
        self.client.login(username="cust", password="Password123!")
        res = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(res.status_code, 302)

    def test_staff_can_access_dashboard_and_update_inventory(self):
        self.client.login(username="admin_staff", password="Password123!")
        res = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(res.status_code, 200)

        inv_res = self.client.post(reverse("dashboard:product_inventory", args=[self.product.pk]), {"stock": 42})
        self.assertRedirects(inv_res, reverse("dashboard:products"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 42)
