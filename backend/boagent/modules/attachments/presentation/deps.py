"""Attachment presentation dependency."""

from fastapi import Request

from boagent.core.config.settings import settings
from boagent.core.infra.cache import RedisClient
from boagent.core.infra.storage import S3Client
from boagent.modules.attachments.application.service import AttachmentService


def get_attachment_service(request: Request) -> AttachmentService:
    """Build a request-scoped S3/Redis attachment service."""
    del request
    storage = S3Client(
        endpoint=settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket=settings.s3_bucket,
        region=settings.s3_region,
        use_ssl=settings.s3_use_ssl,
        max_retries=settings.s3_max_retries,
        max_pool_connections=settings.s3_max_pool_connections,
        connect_timeout=settings.s3_connect_timeout,
        read_timeout=settings.s3_read_timeout,
    )
    return AttachmentService(storage, RedisClient())
