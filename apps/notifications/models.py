from django.db import models
from apps.orders.models import Order


class OrderEvent(models.Model):
    class EventType(models.TextChoices):
        ORDER_CREATED = "ORDER_CREATED", "Order Created"
        PAYMENT_VERIFIED = "PAYMENT_VERIFIED", "Payment Verified"
        STATUS_UPDATED = "STATUS_UPDATED", "Status Updated"
        SNS_PUBLISHED = "SNS_PUBLISHED", "SNS Notification Published"
        EMAIL_SENT = "EMAIL_SENT", "Confirmation Email Sent"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=40, choices=EventType.choices, db_index=True)
    message = models.CharField(max_length=255, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    dynamo_synced = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order", "-created_at"]),
            models.Index(fields=["event_type", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.order.order_number}: {self.event_type}"
