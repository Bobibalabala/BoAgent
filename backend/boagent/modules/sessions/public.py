"""Session 与 Turn 的对外能力。"""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.modules.sessions.domain.errors import error_message as error_message_for_code
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.infrastructure.repo import SessionRepository
from boagent.modules.sessions.infrastructure.repo import TurnRepository


class PublicSessionsCapability:
    """供 execution 使用的 Session 与 Turn 资产端口。"""

    @classmethod
    async def prepare_turn(
        cls,
        session: AsyncSession,
        *,
        owner_id: str,
        agent_id: str,
        agent_version_id: str,
        query: dict[str, Any],
        session_id: str | None,
        turn_id: str | None,
    ) -> tuple[SessionORM, TurnORM]:
        """创建或校验一个 published running Turn。"""
        sessions = SessionRepository(session)
        turns = TurnRepository(session)
        timestamp = now_ms()
        if session_id:
            chat_session = await sessions.aget_owned(session_id, owner_id)
            if chat_session is None:
                raise NotFoundError('session not found', code=40420)
            if chat_session.agent_id != agent_id:
                raise ConflictError('session belongs to another agent', code=40920)
        else:
            chat_session = SessionORM(
                session_id=new_id('session'),
                owner_id=owner_id,
                agent_id=agent_id,
                title=cls.query_text(query)[:200] or None,
                created_at=timestamp,
                updated_at=timestamp,
            )
            await sessions.asave(chat_session)
        if await turns.aget_running(chat_session.session_id) is not None:
            raise ConflictError('session has a running turn', code=40921)
        if turn_id and await turns.aget_for_session(chat_session.session_id, turn_id):
            raise ConflictError('turn already exists', code=40920)
        turn = TurnORM(
            turn_id=turn_id or new_id('turn'),
            session_id=chat_session.session_id,
            agent_id=agent_id,
            agent_version_id=agent_version_id,
            turn_index=await turns.aget_max_index(chat_session.session_id) + 1,
            status='running',
            query=query,
            started_at=timestamp,
            created_at=timestamp,
        )
        await turns.asave(turn)
        chat_session.updated_at = timestamp
        chat_session.last_turn_at = timestamp
        return chat_session, turn

    @classmethod
    async def finalize_turn(
        cls,
        session: AsyncSession,
        turn_id: str,
        *,
        status: str,
        answer: dict[str, Any] | None,
        usage: Mapping[str, Any] | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> TurnORM:
        """保存 Turn 的终态和聚合回答。"""
        turn = await TurnRepository(session).aget_by_id(turn_id)
        if turn is None:
            raise NotFoundError('turn not found', code=40420)
        if turn.status != 'running':
            return turn
        turn.status = status
        turn.answer = answer
        turn.usage = dict(usage) if usage is not None else None
        turn.error_code = error_code
        turn.error_message = error_message or (error_message_for_code(error_code) if error_code else None)
        turn.completed_at = now_ms()
        return turn

    @classmethod
    async def get_context_turns(
        cls,
        session: AsyncSession,
        *,
        session_id: str,
        history_turns: int,
    ) -> list[TurnORM]:
        """获取用于上下文的已完成 Turn。"""
        return await TurnRepository(session).alist_for_context(session_id, history_turns)

    @classmethod
    async def get_session(
        cls,
        session: AsyncSession,
        *,
        session_id: str,
        owner_id: str,
    ) -> SessionORM | None:
        """获取当前用户拥有的 Session。"""
        return await SessionRepository(session).aget_owned(session_id, owner_id)

    @classmethod
    async def count_turns(
        cls,
        session: AsyncSession,
        *,
        agent_ids: Sequence[str] | None = None,
    ) -> int:
        """统计 Turn 总数。

        :param agent_ids: ``None`` 表示不限 Agent 范围（管理员视角）；空序列
            表示调用方没有可见 Agent，直接返回 0 且不发查询。
        """
        if agent_ids is not None and not agent_ids:
            return 0
        return await TurnRepository(session).acount_all(agent_ids)

    @classmethod
    async def count_turns_by_agent(
        cls,
        session: AsyncSession,
        *,
        agent_ids: Sequence[str],
    ) -> dict[str, int]:
        """按 Agent 统计 Turn 数量，单条分组查询。"""
        if not agent_ids:
            return {}
        return await TurnRepository(session).acount_by_agent(agent_ids)

    @staticmethod
    def query_text(query: dict[str, Any]) -> str:
        """提取 query 中的文本，用于 Session 标题。"""
        blocks = query.get('blocks', [])
        if not isinstance(blocks, list):
            return ''
        return ''.join(
            str(block.get('text', ''))
            for block in blocks
            if isinstance(block, Mapping) and block.get('type') == 'text'
        ).strip()
