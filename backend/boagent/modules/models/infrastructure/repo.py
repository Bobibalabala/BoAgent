"""模型目录数据访问层。"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.models.infrastructure.orm import ModelORM


class ModelRepository(BaseRepository[ModelORM]):
    """封装模型单表异步查询。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ModelORM)

    async def aget_by_model_id(self, model_id: str) -> ModelORM | None:
        """按模型 ID 查询。"""
        return await self.session.get(ModelORM, model_id)

    async def alist_by_model_ids(self, model_ids: list[str]) -> list[ModelORM]:
        """按模型 ID 批量查询模型记录。"""
        if not model_ids:
            return []
        stmt = select(ModelORM).where(ModelORM.model_id.in_(model_ids))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_admin(
        self,
        *,
        keyword: str | None = None,
        provider: str | None = None,
        probe_status: str | None = None,
        enabled: int | None = None,
    ) -> list[ModelORM]:
        """查询管理员模型列表。"""
        stmt = select(ModelORM).where(ModelORM.deleted_at.is_(None))
        keyword_condition = self.keyword_condition(
            keyword,
            (ModelORM.model_name, ModelORM.model_alias, ModelORM.description),
        )
        if keyword_condition is not None:
            stmt = stmt.where(keyword_condition)
        if provider:
            stmt = stmt.where(ModelORM.provider == provider)
        if probe_status:
            stmt = stmt.where(ModelORM.probe_status == probe_status)
        if enabled is not None:
            stmt = stmt.where(ModelORM.enabled == enabled)
        stmt = stmt.order_by(ModelORM.updated_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_public(
        self,
        *,
        keyword: str | None = None,
        provider: str | None = None,
        tag: str | None = None,
        vision: bool = False,
    ) -> list[ModelORM]:
        """查询普通用户可用模型。"""
        stmt = select(ModelORM).where(
            ModelORM.enabled == 1,
            ModelORM.deleted_at.is_(None),
        )
        keyword_condition = self.keyword_condition(
            keyword,
            (ModelORM.model_name, ModelORM.model_alias, ModelORM.description),
        )
        if keyword_condition is not None:
            stmt = stmt.where(keyword_condition)
        if provider:
            stmt = stmt.where(ModelORM.provider == provider)
        if tag:
            stmt = stmt.where(ModelORM.tags.contains([tag]))
        result = await self.session.execute(stmt.order_by(ModelORM.model_alias.asc()))
        models = list(result.scalars().all())
        if vision:
            models = [model for model in models if _supports_vision(model)]
        return models


def _supports_vision(model: ModelORM) -> bool:
    """判断已确认能力是否包含图片输入。"""
    operations: list[dict[str, Any]] = (
        model.confirmed_capabilities or {}
    ).get('operations', [])
    return any(
        operation.get('name') == 'chat'
        and 'image' in operation.get('input_modalities', [])
        for operation in operations
    )
