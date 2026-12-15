"""
AWS Lambda Function 2: Email Processor
Triggered by Amazon SNS when an order is placed or its status changes.
Generates a customer order confirmation / status update email and sends it via Amazon SES.
"""

import json
import os
import boto3

SES_SENDER = os.environ.get("AWS_SES_SENDER_EMAIL", "noreply@example.com")
AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")


def lambda_handler(event, context):
    ses = boto3.client("ses", region_name=AWS_REGION)
    sent_count = 0

    records = event.get("Records", [])
    if not records and "customer_email" in event:
        records = [{"Sns": {"Message": json.dumps(event)}}]

    for record in records:
        sns_message = record.get("Sns", {}).get("Message", "{}")
        body = json.loads(sns_message) if isinstance(sns_message, str) else sns_message
        event_type = body.get("event_type", "ORDER_CREATED")
        data = body.get("data", body)

        recipient = data.get("customer_email")
        if not recipient:
            continue

        order_number = data.get("order_number", "N/A")
        total_amount = data.get("total_amount", "0.00")
        status = data.get("status", "PENDING")

        subject = f"ShopCloud Order {order_number} - {event_type.replace('_', ' ').title()}"
        text_body = (
            f"Hello {data.get('customer_name', 'Customer')},\n\n"
            f"Your order {order_number} has been updated.\n"
            f"Event: {event_type}\n"
            f"Current Status: {status}\n"
            f"Order Total: INR {total_amount}\n\n"
            f"Thank you for shopping with ShopCloud!"
        )

        ses.send_email(
            Source=SES_SENDER,
            Destination={"ToAddresses": [recipient]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {"Text": {"Data": text_body, "Charset": "UTF-8"}},
            },
        )
        sent_count += 1

    return {
        "statusCode": 200,
        "body": json.dumps({"emails_sent": sent_count}),
    }
