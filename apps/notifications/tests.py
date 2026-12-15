import json
from decimal import Decimal
from unittest.mock import MagicMock, patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from apps.notifications.models import OrderEvent
from apps.notifications.services import record_and_notify_order_event
from apps.orders.models import Order
from aws_lambda.email_processor.handler import lambda_handler as email_lambda_handler
from aws_lambda.order_logger.handler import lambda_handler as logger_lambda_handler

User = get_user_model()


class NotificationsAndLambdaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="notify_u", email="notify@example.com", password="Password123!")
        self.order = Order.objects.create(
            user=self.user,
            shipping_full_name="Notify User",
            shipping_phone="9999999999",
            shipping_address_line1="10 Cloud Way",
            shipping_city="Pune",
            shipping_state="MH",
            shipping_postal_code="411001",
            subtotal=Decimal("500.00"),
            shipping_cost=Decimal("79.00"),
            total_amount=Decimal("579.00"),
        )

    def test_local_order_event_notification(self):
        event = record_and_notify_order_event(
            order=self.order,
            event_type=OrderEvent.EventType.ORDER_CREATED,
            message="Order created locally",
            send_email=False,
        )
        self.assertEqual(event.order, self.order)
        self.assertFalse(event.dynamo_synced)

    @patch("aws_lambda.order_logger.handler.boto3.resource")
    def test_order_logger_lambda_handler(self, mock_boto_resource):
        mock_table = MagicMock()
        mock_boto_resource.return_value.Table.return_value = mock_table

        sns_event = {
            "Records": [
                {
                    "Sns": {
                        "Message": json.dumps({
                            "event_type": "ORDER_CREATED",
                            "data": {
                                "order_number": self.order.order_number,
                                "customer_email": "notify@example.com",
                                "total_amount": "579.00",
                                "status": "PENDING",
                            },
                        })
                    }
                }
            ]
        }
        result = logger_lambda_handler(sns_event, None)
        self.assertEqual(result["statusCode"], 200)
        mock_table.put_item.assert_called_once()

    @patch("aws_lambda.email_processor.handler.boto3.client")
    def test_email_processor_lambda_handler(self, mock_boto_client):
        mock_ses = MagicMock()
        mock_boto_client.return_value = mock_ses

        sns_event = {
            "Records": [
                {
                    "Sns": {
                        "Message": json.dumps({
                            "event_type": "PAYMENT_VERIFIED",
                            "data": {
                                "order_number": self.order.order_number,
                                "customer_email": "notify@example.com",
                                "customer_name": "Notify User",
                                "total_amount": "579.00",
                                "status": "PAID",
                            },
                        })
                    }
                }
            ]
        }
        result = email_lambda_handler(sns_event, None)
        self.assertEqual(result["statusCode"], 200)
        mock_ses.send_email.assert_called_once()
