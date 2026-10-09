"""Session 与 Turn 的单表仓储。"""

from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM


class SessionRepository(BaseRepository[SessionORM]):
    """Session 单表查询仓储。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, SessionORM)

    async def aget_owned(
        self,
        session_id: str,
        owner_id: str,
    ) -> SessionORM | None:
        """获取当前用户未删除的 Session。"""
        statement = select(SessionORM).where(
            SessionORM.session_id == session_id,
            SessionORM.owner_id == owner_id,
            SessionORM.deleted_at.is_(None),
        )
        return await self.session.scalar(statement)

    async def alist_owned(
        self,
        *,
        owner_id: str,
        agent_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[SessionORM], int]:
        """分页获取当前用户未删除的 Session。"""
        condition = [
            SessionORM.owner_id == owner_id,
            SessionORM.deleted_at.is_(None),
        ]
        if agent_id:
            condition.append(SessionORM.agent_id == agent_id)
        statement = (
            select(SessionORM)
            .where(*condition)
            .order_by(SessionORM.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        count_statement = select(func.count()).select_from(SessionORM).where(*condition)
        result = await self.session.execute(statement)
        total = await self.session.scalar(count_statement) or 0
        return list(result.scalars().all()), total


class TurnRepository(BaseRepository[TurnORM]):
    """Turn 单表查询仓储。"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TurnORM)

    async def aget_for_session(
        self,
        session_id: str,
        turn_id: str,
    ) -> TurnORM | None:
        """获取 Session 中指定 Turn。"""
        statement = select(TurnORM).where(
            TurnORM.session_id == session_id,
            TurnORM.turn_id == turn_id,
        )
        return await self.session.scalar(statement)

    async def aget_running(self, session_id: str) -> TurnORM | None:
        """获取 Session 中正在运行的 Turn。"""
        statement = select(TurnORM).where(
            TurnORM.session_id == session_id,
            TurnORM.status == 'running',
        )
        return await self.session.scalar(statement)

    async def aget_max_index(self, session_id: str) -> int:
        """获取 Session 当前最大的 Turn 顺序。"""
        statement = select(func.max(TurnORM.turn_index)).where(
            TurnORM.session_id == session_id,
        )
        return int(await self.session.scalar(statement) or 0)

    async def alist_for_context(
        self,
        session_id: str,
        limit: int,
    ) -> list[TurnORM]:
        """按顺序获取最近的已完成 Turn。"""
        if limit <= 0:
            return []
        statement = (
            select(TurnORM)
            .where(
                TurnORM.session_id == session_id,
                TurnORM.status == 'completed',
            )
            .order_by(TurnORM.turn_index.desc())
            .limit(limit)
        )
        result = await self.session.execute(statement)
        return list(reversed(result.scalars().all()))

    async def alist_for_session(
        self,
        session_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[TurnORM], int]:
        """分页获取 Session 的 Turn 历史。"""
        statement = (
            select(TurnORM)
            .where(TurnORM.session_id == session_id)
            .order_by(TurnORM.turn_index.asc())
            .offset(offset)
            .limit(limit)
        )
        count_statement = select(func.count()).select_from(TurnORM).where(
            TurnORM.session_id == session_id,
        )
        result = await self.session.execute(statement)
        total = await self.session.scalar(count_statement) or 0
        return list(result.scalars().all()), total

    async def alist_by_ids(self, turn_ids: Sequence[str]) -> list[TurnORM]:
        """按 ID 批量获取 Turn。"""
        if not turn_ids:
            return []
        statement = select(TurnORM).where(TurnORM.turn_id.in_(turn_ids))
        result = await self.session.execute(statement)
        return list(result.scalars().all())
