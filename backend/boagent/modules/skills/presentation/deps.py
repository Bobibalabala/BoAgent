"""Skill HTTP 依赖。"""

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.config import settings
from boagent.core.infra.database import UnitOfWork
from boagent.core.infra.storage import S3Client
from boagent.modules.skills.application.service import SkillService
from boagent.modules.skills.infrastructure.materializer import SkillMaterializationService


def get_skill_service(request: Request) -> SkillService:
    """从请求级 UoW 装配 Skill 应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('skills module requires an AsyncSession')
    storage = S3Client(
        endpoint=settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket='boagent',
        region=settings.s3_region,
        use_ssl=settings.s3_use_ssl,
        max_retries=settings.s3_max_retries,
        max_pool_connections=settings.s3_max_pool_connections,
        connect_timeout=settings.s3_connect_timeout,
        read_timeout=settings.s3_read_timeout,
    )
    materializer = SkillMaterializationService(
        session,
        storage,
        settings.skill_storage_dir,
    )
    return SkillService(session, storage, materializer=materializer)
