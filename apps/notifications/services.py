"""
Notification & Order Event Orchestrator.
Records every order lifecycle event in local DB (OrderEvent), optionally
syncs to DynamoDB, publishes to SNS, and dispatches confirmation/status emails via SES or local backend.
"""

from typing import Optional
from django.template.loader import render_to_string
from apps.notifications.models import OrderEvent
from apps.orders.models import Order
from integrations.aws_dynamodb import log_order_event_to_dynamodb
from integrations.aws_ses import send_transactional_email
from integrations.aws_sns import publish_order_event


def record_and_notify_order_event(
    order: Order,
    event_type: str,
    message: str = "",
    send_email: bool = False,
    email_subject: Optional[str] = None,
) -> OrderEvent:
    """
    Create an OrderEvent record, optionally sync to DynamoDB & publish to SNS,
    and optionally send a customer email.
    """
    payload = {
        "order_number": order.order_number,
        "status": order.status,
        "total_amount": str(order.total_amount),
        "customer_email": order.user.email,
        "customer_name": order.shipping_full_name or order.user.get_full_name() or order.user.username,
    }

    dynamo_result = log_order_event_to_dynamodb(
        order_id=order.order_number,
        event_type=event_type,
        payload=payload,
    )

    event = OrderEvent.objects.create(
        order=order,
        event_type=event_type,
        message=message,
        payload=payload,
        dynamo_synced=bool(dynamo_result.get("synced", False)),
    )

    sns_result = publish_order_event(event_type=event_type, payload=payload)
    if sns_result.get("published"):
        OrderEvent.objects.create(
            order=order,
            event_type=OrderEvent.EventType.SNS_PUBLISHED,
            message=f"Published to SNS ({sns_result.get('message_id', '')})",
            payload=sns_result,
            dynamo_synced=False,
        )

    if send_email and order.user.email:
        subject = email_subject or f"ShopCloud Order {order.order_number} - {order.get_status_display()}"
        text_body = (
            f"Hi {payload['customer_name']},\n\n"
            f"Order Number: {order.order_number}\n"
            f"Status: {order.get_status_display()}\n"
            f"Total: ₹{order.total_amount}\n\n"
            f"{message}\n\n"
            f"Thank you for shopping with ShopCloud!"
        )
        html_body = render_to_string(
            "emails/order_notification.html",
            {"order": order, "message": message, "event_type": event_type},
        )
        email_result = send_transactional_email(
            recipient_email=order.user.email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        if email_result.get("sent"):
            OrderEvent.objects.create(
                order=order,
                event_type=OrderEvent.EventType.EMAIL_SENT,
                message=f"Email dispatched via {email_result.get('mode')}",
                payload=email_result,
                dynamo_synced=False,
            )

    return event
