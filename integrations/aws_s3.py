"""
Amazon S3 Storage Configuration Helper.
Used only when AWS_ENABLED=True and USE_S3=True in environment settings.
"""

from django.conf import settings

try:
    from storages.backends.s3boto3 import S3Boto3Storage
except ImportError:
    S3Boto3Storage = object


class PublicMediaS3Storage(S3Boto3Storage):
    """Stores product images and media in Amazon S3 under /media/."""

    location = "media"
    file_overwrite = False
    default_acl = None


def is_s3_enabled() -> bool:
    return bool(getattr(settings, "USE_S3", False) and getattr(settings, "AWS_STORAGE_BUCKET_NAME", ""))
