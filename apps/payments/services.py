"""
Payment Gateway Verification Services (Test/Sandbox Mode Only).
Never stores card numbers or CVV.
Never trusts client-side payment success without server-side or webhook verification.
"""

import hashlib
import hmac
import uuid
from typing import Tuple
from django.conf import settings
from django.db import transaction
from apps.notifications.models import OrderEvent
from apps.notifications.services import record_and_notify_order_event
from apps.orders.models import Order
from apps.payments.models import Payment


def verify_hmac_sha256_signature(payload_bytes: bytes, signature: str, secret: str) -> bool:
    """Verify webhook/callback HMAC-SHA256 signature in constant time."""
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_stripe_test_signature(payload_bytes: bytes, sig_header: str, secret: str) -> bool:
    """
    Verify Stripe webhook signature header format: t=timestamp,v1=signature.
    Uses HMAC-SHA256 over `timestamp.payload`.
    """
    if not secret or not sig_header:
        return False
    parts = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts[k] = v
    timestamp = parts.get("t")
    v1_sig = parts.get("v1")
    if not timestamp or not v1_sig:
        return False
    signed_payload = f"{timestamp}.".encode("utf-8") + payload_bytes
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1_sig)


def mark_payment_captured(
    payment: Payment,
    provider_payment_id: str = "",
    metadata: dict | None = None,
) -> Tuple[Payment, Order]:
    """Atomically mark a payment as CAPTURED and its order as PAID."""
    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().select_related("order").get(pk=payment.pk)
        locked_order = locked_payment.order

        if locked_payment.status == Payment.Status.CAPTURED:
            return locked_payment, locked_order

        locked_payment.status = Payment.Status.CAPTURED
        locked_payment.signature_verified = True
        locked_payment.provider_payment_id = provider_payment_id or f"PAY-{uuid.uuid4().hex[:12].upper()}"
        if metadata:
            # Sanitize: never persist card/cvv keys even if sent in metadata
            safe_meta = {
                k: v
                for k, v in metadata.items()
                if not any(forbidden in k.lower() for forbidden in ("card", "cvv", "cvc", "pan"))
            }
            locked_payment.raw_metadata = safe_meta
        locked_payment.save()

        if locked_order.status == Order.Status.PENDING:
            locked_order.status = Order.Status.PAID
            locked_order.save(update_fields=["status", "updated_at"])

    record_and_notify_order_event(
        order=locked_order,
        event_type=OrderEvent.EventType.PAYMENT_VERIFIED,
        message=f"Payment verified via {locked_payment.get_provider_display()} ({locked_payment.provider_payment_id}).",
        send_email=True,
        email_subject=f"Order Confirmed: {locked_order.order_number}",
    )
    return locked_payment, locked_order


def mark_payment_failed(payment: Payment, reason: str = "Payment failed") -> Payment:
    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)
        locked_payment.status = Payment.Status.FAILED
        locked_payment.raw_metadata = {"failure_reason": reason}
        locked_payment.save(update_fields=["status", "raw_metadata", "updated_at"])
    return locked_payment
