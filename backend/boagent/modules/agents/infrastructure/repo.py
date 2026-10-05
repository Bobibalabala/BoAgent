"""Agent 单表查询仓储。"""

from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.agents.infrastructure.orm import AgentORM


class AgentRepository(BaseRepository[AgentORM]):
    """封装 Agent 编辑态的异步单表访问。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AgentORM)

    async def aget_visible(
        self,
        agent_id: str,
        *,
        owner_id: str | None = None,
    ) -> AgentORM | None:
        """按可见范围获取未删除 Agent。"""
        stmt = select(AgentORM).where(
            AgentORM.agent_id == agent_id,
            AgentORM.deleted_at.is_(None),
        )
        if owner_id is not None:
            stmt = stmt.where(AgentORM.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def alist_runtime_agents(self) -> list[AgentORM]:
        """查询所有未软删除且未归档的 Agent，供运行时 spec 同步使用。"""
        stmt = select(AgentORM).where(
            AgentORM.deleted_at.is_(None),
            AgentORM.status != 'archived',
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_page(
        self,
        *,
        owner_id: str | None,
        keyword: str | None,
        page: int,
        page_size: int,
        include_archived: bool = False,
    ) -> tuple[list[AgentORM], int]:
        """按权限范围分页查询 Agent。"""
        conditions = [AgentORM.deleted_at.is_(None)]
        if owner_id is not None:
            conditions.append(AgentORM.owner_id == owner_id)
        if not include_archived:
            conditions.append(AgentORM.status != 'archived')
        keyword_condition = self.keyword_condition(
            keyword,
            (AgentORM.name, AgentORM.description),
        )
        if keyword_condition is not None:
            conditions.append(keyword_condition)

        count_stmt = select(func.count()).select_from(AgentORM).where(*conditions)
        total = int((await self.session.execute(count_stmt)).scalar_one())
        stmt = (
            select(AgentORM)
            .where(*conditions)
            .order_by(AgentORM.name.asc(), AgentORM.agent_id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total
