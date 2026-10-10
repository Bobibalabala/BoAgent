"""工具目录数据访问层。"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.tools.infrastructure.orm import ToolORM


class ToolRepository(BaseRepository[ToolORM]):
    """封装工具目录单表异步查询。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ToolORM)

    async def aget_by_tool_id(self, tool_id: str) -> ToolORM | None:
        """按工具 ID 查询工具。"""
        return await self.session.get(ToolORM, tool_id)

    async def aget_by_name(self, name: str) -> ToolORM | None:
        """按模型调用名称查询工具。"""
        stmt = select(ToolORM).where(ToolORM.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def alist_by_tool_ids(
        self,
        tool_ids: Sequence[str],
    ) -> list[ToolORM]:
        """按工具 ID 批量查询工具。"""
        if not tool_ids:
            return []
        stmt = select(ToolORM).where(ToolORM.tool_id.in_(tool_ids))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_active(self) -> list[ToolORM]:
        """查询未删除工具目录。"""
        stmt = select(ToolORM).where(ToolORM.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_usable(self) -> list[ToolORM]:
        """查询普通用户可绑定的工具。"""
        stmt = select(ToolORM).where(
            ToolORM.deleted_at.is_(None),
            ToolORM.enabled == 1,
            ToolORM.implementation_available == 1,
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


__all__ = ['ToolRepository']
