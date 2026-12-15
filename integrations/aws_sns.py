"""
Amazon SNS Integration for Order-Placed & Status-Update Notifications.
Falls back to structured local logging when AWS_ENABLED=False or topic ARN is unset.
"""

import json
import logging
from typing import Any, Dict

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings

logger = logging.getLogger(__name__)


def publish_order_event(event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Publish an order event to Amazon SNS if configured; otherwise log locally.
    Returns a dict describing the dispatch result.
    """
    topic_arn = getattr(settings, "AWS_SNS_ORDER_TOPIC_ARN", "")
    aws_enabled = getattr(settings, "AWS_ENABLED", False)

    message_body = {
        "event_type": event_type,
        "data": payload,
    }

    if not aws_enabled or not topic_arn:
        logger.info("[LOCAL SNS FALLBACK] event=%s payload=%s", event_type, json.dumps(payload, default=str))
        return {"mode": "local_fallback", "published": False, "reason": "AWS_ENABLED=False or topic ARN unset"}

    try:
        client = boto3.client("sns", region_name=getattr(settings, "AWS_REGION", "ap-south-1"))
        response = client.publish(
            TopicArn=topic_arn,
            Subject=f"ShopCloud Order Event: {event_type}",
            Message=json.dumps(message_body, default=str),
            MessageAttributes={
                "event_type": {
                    "DataType": "String",
                    "StringValue": event_type,
                }
            },
        )
        message_id = response.get("MessageId", "")
        logger.info("Published SNS event=%s message_id=%s", event_type, message_id)
        return {"mode": "aws_sns", "published": True, "message_id": message_id}
    except (BotoCoreError, ClientError) as exc:
        logger.warning("SNS publish failed (%s); continuing with local fallback.", exc)
        return {"mode": "local_fallback", "published": False, "error": str(exc)}
