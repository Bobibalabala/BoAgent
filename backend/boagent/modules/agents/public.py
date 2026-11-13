"""跨模块 Agent 引用查询端口。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.modules.agents.infrastructure.orm import AgentORM


class PublicAgentsCapability:
    """提供 Agent 资源引用的只读查询能力。"""

    @classmethod
    async def alist_names(
        cls,
        session: AsyncSession,
        agent_ids: list[str],
    ) -> dict[str, str]:
        """按 ID 批量读取未删除 Agent 名称。"""
        if not agent_ids:
            return {}
        statement = select(AgentORM.agent_id, AgentORM.name).where(
            AgentORM.agent_id.in_(agent_ids),
            AgentORM.deleted_at.is_(None),
        )
        result = await session.execute(statement)
        return {agent_id: name for agent_id, name in result.all()}

    @classmethod
    async def ais_skill_referenced(
        cls,
        session: AsyncSession,
        skill_id: str,
    ) -> bool:
        """检查任意 Agent 是否引用 Skill。"""
        result = await session.execute(select(AgentORM.skill_ids))
        return any(skill_id in (skill_ids or []) for skill_ids in result.scalars())


__all__ = ['PublicAgentsCapability']
