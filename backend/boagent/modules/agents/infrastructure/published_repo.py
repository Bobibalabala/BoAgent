"""Agent 已发布版本单表仓储。"""

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.agents.infrastructure.published_orm import AgentPublishedORM


class AgentPublishedRepository(BaseRepository[AgentPublishedORM]):
    """封装 Agent 已发布版本的异步单表访问。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AgentPublishedORM)

    async def aget_for_agent(
        self,
        agent_id: str,
        version_id: str,
    ) -> AgentPublishedORM | None:
        """按 Agent 和发布记录 ID 查询版本。"""
        stmt = select(AgentPublishedORM).where(
            AgentPublishedORM.agent_id == agent_id,
            AgentPublishedORM.version_id == version_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def aget_max_version(self, agent_id: str) -> int:
        """查询 Agent 已使用的最大版本号。"""
        stmt = select(func.max(AgentPublishedORM.version)).where(
            AgentPublishedORM.agent_id == agent_id,
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one() or 0)

    async def alist_by_ids(
        self,
        version_ids: list[str],
    ) -> list[AgentPublishedORM]:
        """按发布记录 ID 批量查询版本。"""
        if not version_ids:
            return []
        stmt = select(AgentPublishedORM).where(
            AgentPublishedORM.version_id.in_(version_ids),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_for_agent(self, agent_id: str) -> list[AgentPublishedORM]:
        """按版本号倒序查询 Agent 的发布记录。"""
        stmt = (
            select(AgentPublishedORM)
            .where(AgentPublishedORM.agent_id == agent_id)
            .order_by(
                AgentPublishedORM.version.desc(),
                AgentPublishedORM.version_id.desc(),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
