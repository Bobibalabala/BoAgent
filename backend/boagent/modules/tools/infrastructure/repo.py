"""工具目录数据访问层。"""

from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy import or_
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
        """查询普通用户可见的启用工具，包括实现暂不可用的工具。"""
        stmt = select(ToolORM).where(
            ToolORM.deleted_at.is_(None),
            ToolORM.enabled == 1,
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_active_page(
        self,
        *,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[ToolORM], int]:
        """按名称或描述搜索全部未删除工具并返回一页结果。"""
        filters = [ToolORM.deleted_at.is_(None)]
        normalized_keyword = keyword.strip() if keyword else ''
        if normalized_keyword:
            pattern = f'%{normalized_keyword}%'
            filters.append(
                or_(
                    func.lower(ToolORM.name).like(pattern.lower()),
                    func.lower(ToolORM.description).like(pattern.lower()),
                ),
            )
        count_stmt = select(func.count()).select_from(ToolORM).where(*filters)
        total = await self.session.scalar(count_stmt) or 0
        stmt = (
            select(ToolORM)
            .where(*filters)
            .order_by(ToolORM.name.asc(), ToolORM.tool_id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def alist_enabled_page(
        self,
        *,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[ToolORM], int]:
        """按名称或描述搜索启用工具并返回一页结果。"""
        filters = [
            ToolORM.deleted_at.is_(None),
            ToolORM.enabled == 1,
        ]
        normalized_keyword = keyword.strip() if keyword else ''
        if normalized_keyword:
            pattern = f'%{normalized_keyword}%'
            filters.append(
                or_(
                    func.lower(ToolORM.name).like(pattern.lower()),
                    func.lower(ToolORM.description).like(pattern.lower()),
                ),
            )
        count_stmt = select(func.count()).select_from(ToolORM).where(*filters)
        total = await self.session.scalar(count_stmt) or 0
        stmt = (
            select(ToolORM)
            .where(*filters)
            .order_by(ToolORM.name.asc(), ToolORM.tool_id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total


__all__ = ['ToolRepository']
