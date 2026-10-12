"""MCP 目录数据访问层。"""

from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.mcp.infrastructure.orm import MCPORM


class MCPRepository(BaseRepository[MCPORM]):
    """封装 MCP 单表异步查询。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MCPORM)

    async def aget_by_mcp_id(self, mcp_id: str) -> MCPORM | None:
        """按 ID 查询 MCP。"""
        return await self.session.get(MCPORM, mcp_id)

    async def aget_by_name(self, name: str) -> MCPORM | None:
        """按展示名称查询 MCP。"""
        return await self._get_one(MCPORM.name == name)

    async def aget_by_namespace(self, namespace: str) -> MCPORM | None:
        """按工具命名空间查询 MCP。"""
        return await self._get_one(MCPORM.tool_namespace == namespace)

    async def alist_active_page(
        self,
        *,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[MCPORM], int]:
        """查询未删除 MCP 分页。"""
        filters = [MCPORM.deleted_at.is_(None)]
        normalized = keyword.strip() if keyword else ''
        if normalized:
            pattern = f'%{normalized}%'
            filters.append(or_(
                func.lower(MCPORM.name).like(pattern.lower()),
                func.lower(MCPORM.description).like(pattern.lower()),
            ))
        total = await self.session.scalar(
            select(func.count()).select_from(MCPORM).where(*filters),
        ) or 0
        result = await self.session.execute(
            select(MCPORM)
            .where(*filters)
            .order_by(MCPORM.name.asc(), MCPORM.mcp_id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size),
        )
        return list(result.scalars().all()), total

    async def _get_one(self, condition: object) -> MCPORM | None:
        result = await self.session.execute(select(MCPORM).where(condition))
        return result.scalar_one_or_none()


__all__ = ['MCPRepository']
