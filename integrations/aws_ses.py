"""
Amazon SES Email Integration.
Uses Amazon SES when AWS_ENABLED=True and USE_SES=True;
otherwise uses Django's configured EMAIL_BACKEND (console in local dev).
"""

import logging
from typing import Dict, Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_transactional_email(
    recipient_email: str,
    subject: str,
    text_body: str,
    html_body: str = "",
) -> Dict[str, Any]:
    """Send an email via Amazon SES or Django's local email backend."""
    if not recipient_email:
        return {"sent": False, "mode": "skipped", "reason": "No recipient email"}

    use_ses = getattr(settings, "USE_SES", False) and getattr(settings, "AWS_ENABLED", False)
    sender = getattr(settings, "AWS_SES_SENDER_EMAIL", getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@example.com"))

    if not use_ses:
        send_mail(
            subject=subject,
            message=text_body,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", sender),
            recipient_list=[recipient_email],
            html_message=html_body or None,
            fail_silently=False,
        )
        return {"sent": True, "mode": "django_backend"}

    try:
        client = boto3.client("ses", region_name=getattr(settings, "AWS_REGION", "ap-south-1"))
        body_payload: Dict[str, Any] = {"Text": {"Data": text_body, "Charset": "UTF-8"}}
        if html_body:
            body_payload["Html"] = {"Data": html_body, "Charset": "UTF-8"}

        response = client.send_email(
            Source=sender,
            Destination={"ToAddresses": [recipient_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": body_payload,
            },
        )
        return {"sent": True, "mode": "aws_ses", "message_id": response.get("MessageId", "")}
    except (BotoCoreError, ClientError) as exc:
        logger.warning("SES send_email failed (%s); falling back to Django email backend.", exc)
        send_mail(
            subject=subject,
            message=text_body,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", sender),
            recipient_list=[recipient_email],
            html_message=html_body or None,
            fail_silently=True,
        )
        return {"sent": True, "mode": "django_fallback", "error": str(exc)}
