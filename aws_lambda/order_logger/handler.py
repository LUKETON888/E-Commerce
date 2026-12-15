"""
AWS Lambda Function 1: Order Logger
Triggered by Amazon SNS (or SQS/EventBridge) when an order event is published.
Processes the event payload and stores an immutable audit log in Amazon DynamoDB.

DynamoDB Table:
  - Partition Key: order_id (S)
  - Sort Key: event_timestamp (S)
"""

import json
import os
from datetime import datetime, timezone
import boto3

DYNAMODB_TABLE = os.environ.get("AWS_DYNAMODB_ORDER_LOGS_TABLE", "ecommerce-order-logs")
AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")


def lambda_handler(event, context):
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    table = dynamodb.Table(DYNAMODB_TABLE)
    processed = 0

    records = event.get("Records", [])
    if not records and "order_id" in event:
        # Support direct invocation for testing
        records = [{"Sns": {"Message": json.dumps(event)}}]

    for record in records:
        sns_message = record.get("Sns", {}).get("Message", "{}")
        body = json.loads(sns_message) if isinstance(sns_message, str) else sns_message
        data = body.get("data", body)

        order_id = str(data.get("order_number") or data.get("order_id") or "UNKNOWN")
        event_type = str(body.get("event_type", "ORDER_EVENT"))
        timestamp = datetime.now(timezone.utc).isoformat()

        table.put_item(
            Item={
                "order_id": order_id,
                "event_timestamp": timestamp,
                "event_type": event_type,
                "customer_email": str(data.get("customer_email", "")),
                "total_amount": str(data.get("total_amount", "0.00")),
                "status": str(data.get("status", "")),
                "raw_payload": json.dumps(data),
            }
        )
        processed += 1

    return {
        "statusCode": 200,
        "body": json.dumps({"processed_records": processed, "table": DYNAMODB_TABLE}),
    }
