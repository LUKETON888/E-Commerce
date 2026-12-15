"""
Amazon DynamoDB Integration for Order Event Logging.
Table schema:
  - Partition Key: order_id (String, e.g. ORD-XXXXXXXXXX)
  - Sort Key: event_timestamp (String, ISO-8601 UTC timestamp)
Falls back to local OrderEvent SQLite/PostgreSQL table when AWS_ENABLED=False.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings

logger = logging.getLogger(__name__)


def log_order_event_to_dynamodb(
    order_id: str,
    event_type: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Write an order event item to Amazon DynamoDB if AWS is enabled."""
    aws_enabled = getattr(settings, "AWS_ENABLED", False)
    table_name = getattr(settings, "AWS_DYNAMODB_ORDER_LOGS_TABLE", "")
    timestamp = datetime.now(timezone.utc).isoformat()

    if not aws_enabled or not table_name:
        logger.info("[LOCAL DYNAMODB FALLBACK] order_id=%s event=%s ts=%s", order_id, event_type, timestamp)
        return {"mode": "local_fallback", "synced": False}

    try:
        dynamodb = boto3.resource("dynamodb", region_name=getattr(settings, "AWS_REGION", "ap-south-1"))
        table = dynamodb.Table(table_name)
        table.put_item(
            Item={
                "order_id": order_id,
                "event_timestamp": timestamp,
                "event_type": event_type,
                "payload": payload,
            }
        )
        return {"mode": "aws_dynamodb", "synced": True, "timestamp": timestamp}
    except (BotoCoreError, ClientError) as exc:
        logger.warning("DynamoDB put_item failed (%s); falling back to local DB only.", exc)
        return {"mode": "local_fallback", "synced": False, "error": str(exc)}
