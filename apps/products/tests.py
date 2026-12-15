from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from apps.products.models import Category, Product


class ProductCatalogTests(TestCase):
    def setUp(self):
        self.cat_elec = Category.objects.create(name="Electronics", slug="electronics")
        self.cat_home = Category.objects.create(name="Home", slug="home")
        self.p1 = Product.objects.create(
            category=self.cat_elec,
            name="Noise Cancelling Headphones",
            sku="HD-100",
            description="Wireless over-ear headphones",
            price=Decimal("2999.00"),
            stock=10,
            is_featured=True,
        )
        self.p2 = Product.objects.create(
            category=self.cat_home,
            name="Ceramic Desk Lamp",
            sku="LP-200",
            description="Warm LED lamp",
            price=Decimal("899.00"),
            stock=0,
        )

    def test_product_listing_and_detail(self):
        res = self.client.get(reverse("products:list"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Noise Cancelling Headphones")
        self.assertContains(res, "Ceramic Desk Lamp")

        detail_res = self.client.get(self.p1.get_absolute_url())
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, "HD-100")

    def test_product_search_and_category_filter(self):
        res = self.client.get(reverse("products:list"), {"q": "Headphones"})
        self.assertContains(res, "Noise Cancelling Headphones")
        self.assertNotContains(res, "Ceramic Desk Lamp")

        res_cat = self.client.get(reverse("products:list"), {"category": "home", "in_stock": "1"})
        self.assertNotContains(res_cat, "Ceramic Desk Lamp")
