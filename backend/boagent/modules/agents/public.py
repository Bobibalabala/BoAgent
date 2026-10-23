"""跨模块 Agent 引用查询端口。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.modules.agents.infrastructure.orm import AgentORM


class PublicAgentsCapability:
    """提供 Agent 资源引用的只读查询能力。"""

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
