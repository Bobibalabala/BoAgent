"""Agent 单表查询仓储。"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import and_
from sqlalchemy import case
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

    async def acount_stats(self, *, owner_id: str | None) -> 'AgentStatsCounts':
        """按权限范围聚合统计 Agent 数量。

        一次查询里同时算出总数、启用数和运行中数。运行中口径与运行时
        stream 资格一致：``enabled = 1`` 且 ``published_version`` 非空，
        不看编辑态的 ``status``。

        :param owner_id: ``None`` 表示管理员视角，不限所有者。
        """
        conditions = _dashboard_conditions(owner_id)
        stmt = select(
            func.count().label('total'),
            func.coalesce(func.sum(AgentORM.enabled), 0).label('enabled'),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                AgentORM.enabled == 1,
                                AgentORM.published_version.is_not(None),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label('running'),
        ).where(*conditions)
        row = (await self.session.execute(stmt)).one()
        return AgentStatsCounts(
            total=int(row.total),
            enabled=int(row.enabled),
            running=int(row.running),
        )

    async def acount_by_status(self, *, owner_id: str | None) -> dict[str, int]:
        """按编辑态 status 分组统计，不含已删除；是否含归档由调用方解读。"""
        conditions = _dashboard_conditions(owner_id, include_archived=True)
        stmt = (
            select(AgentORM.status, func.count())
            .where(*conditions)
            .group_by(AgentORM.status)
        )
        result = await self.session.execute(stmt)
        return {status: int(total) for status, total in result.all()}

    async def alist_recent(
        self,
        *,
        owner_id: str | None,
        limit: int,
    ) -> list[AgentORM]:
        """按最近更新时间取 Agent，排除已删除与已归档。"""
        stmt = (
            select(AgentORM)
            .where(*_dashboard_conditions(owner_id))
            .order_by(AgentORM.updated_at.desc(), AgentORM.agent_id.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def alist_visible_ids(self, *, owner_id: str | None) -> list[str]:
        """取权限范围内全部 Agent ID，供跨模块 Turn 统计收窄范围。"""
        stmt = select(AgentORM.agent_id).where(*_dashboard_conditions(owner_id))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


@dataclass(frozen=True)
class AgentStatsCounts:
    """Agent 数量聚合结果。"""

    total: int
    enabled: int
    running: int


def _dashboard_conditions(
    owner_id: str | None,
    *,
    include_archived: bool = False,
) -> list[Any]:
    """构造总览统计的权限与状态条件。

    默认排除已归档，与 ``alist_page`` 的列表口径一致；状态分布需要看到
    ``archived`` 键时传 ``include_archived=True``。
    """
    conditions: list[Any] = [AgentORM.deleted_at.is_(None)]
    if owner_id is not None:
        conditions.append(AgentORM.owner_id == owner_id)
    if not include_archived:
        conditions.append(AgentORM.status != 'archived')
    return conditions
