import json
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.services import (
    mark_payment_captured,
    mark_payment_failed,
    verify_hmac_sha256_signature,
    verify_stripe_test_signature,
)


@login_required
def payment_process_view(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related("payment").prefetch_related("items"),
        order_number=order_number,
        user=request.user,
    )
    payment = order.payment

    if payment.status == Payment.Status.CAPTURED:
        return redirect("orders:confirmation", order_number=order.order_number)

    if request.method == "POST":
        action = request.POST.get("action", "approve")
        # In local/sandbox mode, server executes payment verification directly
        if payment.provider == Payment.Provider.MOCK or settings.DEBUG:
            if action == "approve":
                mark_payment_captured(
                    payment=payment,
                    metadata={"mode": "sandbox_server_verified", "provider": payment.provider},
                )
                messages.success(request, "Payment verified and order confirmed!")
                return redirect("orders:confirmation", order_number=order.order_number)
            else:
                mark_payment_failed(payment, reason="Simulated payment failure in sandbox.")
                messages.error(request, "Payment failed. You can retry below.")
                return redirect("payments:process", order_number=order.order_number)

        messages.error(request, "Live browser confirmation is disabled; awaiting gateway webhook verification.")
        return redirect("payments:process", order_number=order.order_number)

    return render(
        request,
        "payments/process.html",
        {
            "order": order,
            "payment": payment,
            "stripe_public_key": settings.STRIPE_PUBLIC_KEY,
            "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        },
    )


@csrf_exempt
@require_POST
def payment_webhook_view(request, provider):
    """
    Verified payment gateway webhook endpoint.
    Rejects unverified signatures and never trusts unsigned browser callbacks.
    """
    raw_body = request.body
    provider = provider.lower()

    if provider == "razorpay":
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not verify_hmac_sha256_signature(raw_body, signature, settings.RAZORPAY_WEBHOOK_SECRET):
            return HttpResponseForbidden("Invalid Razorpay webhook signature.")
    elif provider == "stripe":
        signature = request.headers.get("Stripe-Signature", "")
        if not verify_stripe_test_signature(raw_body, signature, settings.STRIPE_WEBHOOK_SECRET):
            return HttpResponseForbidden("Invalid Stripe webhook signature.")
    else:
        return HttpResponseBadRequest("Unsupported webhook provider.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponseBadRequest("Invalid JSON payload.")

    order_number = payload.get("order_number")
    provider_payment_id = payload.get("provider_payment_id", "")
    event_status = payload.get("status", "captured").lower()

    if not order_number:
        return HttpResponseBadRequest("Missing order_number.")

    payment = get_object_or_404(Payment, order__order_number=order_number)
    if event_status in ("captured", "succeeded", "paid"):
        mark_payment_captured(
            payment=payment,
            provider_payment_id=provider_payment_id,
            metadata={"webhook_provider": provider, "event": payload.get("event", "payment.captured")},
        )
        return JsonResponse({"status": "verified", "order_number": order_number})

    mark_payment_failed(payment, reason=f"Webhook status: {event_status}")
    return JsonResponse({"status": "failed", "order_number": order_number})
