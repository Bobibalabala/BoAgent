"""Execution HTTP 依赖。"""

from fastapi import Request

from boagent.core.config import settings
from boagent.core.infra.storage import S3Client
from boagent.modules.execution.application.turn_service import TurnService


def get_turn_service(request: Request) -> TurnService:
    """获取请求级 turn service。"""
    service = getattr(request.app.state, 'turn_service', None)
    if service is None:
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
        service = TurnService(storage=storage)
        request.app.state.turn_service = service
    return service
