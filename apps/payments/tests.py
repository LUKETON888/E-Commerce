import hashlib
import hmac
import json
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from apps.notifications.models import OrderEvent
from apps.orders.models import Order
from apps.payments.models import Payment

User = get_user_model()


class PaymentVerificationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="payer", email="payer@example.com", password="Password123!")
        self.order = Order.objects.create(
            user=self.user,
            shipping_full_name="Payer",
            shipping_phone="9876543210",
            shipping_address_line1="100 Main Rd",
            shipping_city="Mumbai",
            shipping_state="MH",
            shipping_postal_code="400001",
            subtotal=Decimal("1000.00"),
            shipping_cost=Decimal("0.00"),
            total_amount=Decimal("1000.00"),
        )
        self.payment = Payment.objects.create(
            order=self.order,
            provider=Payment.Provider.MOCK,
            amount=Decimal("1000.00"),
        )

    def test_mock_payment_confirmation_and_email(self):
        self.client.login(username="payer", password="Password123!")
        res = self.client.post(reverse("payments:process", args=[self.order.order_number]), {"action": "approve"})
        self.assertRedirects(res, reverse("orders:confirmation", args=[self.order.order_number]))

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.CAPTURED)
        self.assertTrue(self.payment.signature_verified)
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertTrue(OrderEvent.objects.filter(order=self.order, event_type=OrderEvent.EventType.PAYMENT_VERIFIED).exists())
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(RAZORPAY_WEBHOOK_SECRET="test_rzp_secret")
    def test_razorpay_webhook_signature_verification(self):
        self.payment.provider = Payment.Provider.RAZORPAY
        self.payment.save()

        payload = json.dumps({
            "order_number": self.order.order_number,
            "provider_payment_id": "pay_rzp_12345",
            "status": "captured",
        }).encode("utf-8")

        # Invalid signature rejected
        bad_res = self.client.post(
            reverse("payments:webhook", args=["razorpay"]),
            data=payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="invalid_sig",
        )
        self.assertEqual(bad_res.status_code, 403)

        # Valid HMAC signature accepted
        valid_sig = hmac.new(b"test_rzp_secret", payload, hashlib.sha256).hexdigest()
        good_res = self.client.post(
            reverse("payments:webhook", args=["razorpay"]),
            data=payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=valid_sig,
        )
        self.assertEqual(good_res.status_code, 200)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.CAPTURED)
