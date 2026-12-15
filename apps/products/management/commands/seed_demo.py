from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.products.models import Category, Product


class Command(BaseCommand):
    help = "Seed sample categories and products for local development."

    def handle(self, *args, **options):
        categories_data = [
            ("Electronics", "electronics", "Laptops, audio, and smart devices"),
            ("Workspace", "workspace", "Ergonomic desks, stands, and accessories"),
            ("Wearables", "wearables", "Smartwatches and fitness trackers"),
            ("Accessories", "accessories", "Cables, hubs, and travel gear"),
        ]
        cat_map = {}
        for name, slug, desc in categories_data:
            cat, _ = Category.objects.get_or_create(slug=slug, defaults={"name": name, "description": desc})
            cat_map[slug] = cat

        products_data = [
            ("ProBook Wireless Headphones", "ELEC-HD-001", "electronics", Decimal("4999.00"), 25, True, Decimal("4.80")),
            ("UltraSharp 4K USB-C Hub", "ACC-HB-002", "accessories", Decimal("2499.00"), 40, True, Decimal("4.65")),
            ("ErgoLift Aluminum Laptop Stand", "WRK-ST-003", "workspace", Decimal("1899.00"), 30, True, Decimal("4.75")),
            ("PulseFit Smart Watch S2", "WRB-SW-004", "wearables", Decimal("6499.00"), 15, True, Decimal("4.70")),
            ("MechKey 75% Tactile Keyboard", "WRK-KB-005", "workspace", Decimal("5499.00"), 18, False, Decimal("4.90")),
            ("GaN 65W Fast Charger", "ACC-CH-006", "accessories", Decimal("1499.00"), 50, False, Decimal("4.55")),
        ]
        for name, sku, cat_slug, price, stock, featured, rating in products_data:
            Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "category": cat_map[cat_slug],
                    "name": name,
                    "short_description": f"High-performance {name.lower()} built for daily reliability.",
                    "description": f"{name} delivers commercial-grade quality, modern design, and dependable performance.",
                    "price": price,
                    "stock": stock,
                    "is_featured": featured,
                    "rating": rating,
                    "review_count": 24,
                },
            )
        self.stdout.write(self.style.SUCCESS("Demo catalog seeded successfully."))
