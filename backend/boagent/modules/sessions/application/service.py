"""Session 与 Turn 的应用服务。"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.modules.shared import PublicAgentsCapability
from boagent.modules.shared import PublicExecutionWorkspaceCapability
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.infrastructure.repo import SessionRepository
from boagent.modules.sessions.infrastructure.repo import TurnRepository

_SESSION_NOT_FOUND = 40420
_TURN_CONFLICT = 40920
_SESSION_BUSY = 40921


@dataclass(frozen=True)
class SessionWorkspaceFile:
    """Safe workspace file metadata returned to a Session owner."""

    path: str
    name: str
    size: int
    media_type: str
    modified_at: int


@dataclass(frozen=True)
class SessionListItem:
    """会话列表展示所需的只读数据。"""

    session: SessionORM
    agent_name: str
    turn_count: int


class SessionService:
    """编排 published Agent 的 Session 与 Turn 生命周期。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._sessions = SessionRepository(session)
        self._turns = TurnRepository(session)

    async def aprepare_turn(
        self,
        *,
        owner_id: str,
        agent_id: str,
        agent_version_id: str,
        query: dict[str, Any],
        session_id: str | None,
        turn_id: str | None,
    ) -> tuple[SessionORM, TurnORM]:
        """创建或校验一个 published running Turn。"""
        timestamp = now_ms()
        if session_id:
            chat_session = await self._sessions.aget_owned(session_id, owner_id)
            if chat_session is None:
                raise NotFoundError('session not found', code=_SESSION_NOT_FOUND)
            if chat_session.agent_id != agent_id:
                raise ConflictError('session belongs to another agent', code=_TURN_CONFLICT)
        else:
            chat_session = SessionORM(
                session_id=new_id('session'),
                owner_id=owner_id,
                agent_id=agent_id,
                title=_query_title(query),
                created_at=timestamp,
                updated_at=timestamp,
            )
            await self._sessions.asave(chat_session)

        running = await self._turns.aget_running(chat_session.session_id)
        if running is not None:
            raise ConflictError('session has a running turn', code=_SESSION_BUSY)

        if turn_id:
            existing = await self._turns.aget_for_session(chat_session.session_id, turn_id)
            if existing is not None:
                raise ConflictError('turn already exists', code=_TURN_CONFLICT)
        turn = TurnORM(
            turn_id=turn_id or new_id('turn'),
            session_id=chat_session.session_id,
            agent_id=agent_id,
            agent_version_id=agent_version_id,
            turn_index=await self._turns.aget_max_index(chat_session.session_id) + 1,
            status='running',
            query=query,
            started_at=timestamp,
            created_at=timestamp,
        )
        await self._turns.asave(turn)
        chat_session.updated_at = timestamp
        chat_session.last_turn_at = timestamp
        return chat_session, turn

    async def alist_context_turns(
        self,
        session_id: str,
        *,
        history_turns: int,
    ) -> list[TurnORM]:
        """获取用于 Agent 上下文的已完成 Turn。"""
        return await self._turns.alist_for_context(session_id, history_turns)

    async def afinalize_turn(
        self,
        turn_id: str,
        *,
        status: str,
        answer: dict[str, Any] | None = None,
        usage: Mapping[str, Any] | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> TurnORM:
        """保存 Turn 终态和已聚合的回答。"""
        turn = await self._turns.aget_by_id(turn_id)
        if turn is None:
            raise NotFoundError('turn not found', code=_SESSION_NOT_FOUND)
        if turn.status != 'running':
            return turn
        turn.status = status
        turn.answer = answer
        turn.usage = dict(usage) if usage is not None else None
        turn.error_code = error_code
        turn.error_message = error_message
        turn.completed_at = now_ms()
        return turn

    async def alist_sessions(
        self,
        *,
        owner_id: str,
        agent_id: str | None,
        created_from: int | None,
        created_to: int | None,
        page: int,
        page_size: int,
    ) -> tuple[list[SessionListItem], int]:
        """分页读取当前用户的 Session。"""
        normalized_page = max(page, 1)
        normalized_size = min(max(page_size, 1), 100)
        candidate_agent_ids = await self._sessions.alist_agent_ids(
            owner_id=owner_id,
            agent_id=agent_id,
            created_from=created_from,
            created_to=created_to,
        )
        agent_names = await PublicAgentsCapability.alist_names(
            self._session,
            candidate_agent_ids,
        )
        sessions, total = await self._sessions.alist_owned(
            owner_id=owner_id,
            agent_id=agent_id,
            created_from=created_from,
            created_to=created_to,
            agent_ids=list(agent_names),
            limit=normalized_size,
            offset=(normalized_page - 1) * normalized_size,
        )
        turn_counts = await self._turns.acount_by_session(
            [chat_session.session_id for chat_session in sessions],
        )
        return [
            SessionListItem(
                session=chat_session,
                agent_name=agent_names[chat_session.agent_id],
                turn_count=turn_counts.get(chat_session.session_id, 0),
            )
            for chat_session in sessions
        ], total

    async def aget_owned_session(
        self,
        session_id: str,
        *,
        owner_id: str,
    ) -> SessionORM:
        """Return an active Session owned by the caller."""
        chat_session = await self._sessions.aget_owned(session_id, owner_id)
        if chat_session is None:
            raise NotFoundError('session not found', code=_SESSION_NOT_FOUND)
        return chat_session

    async def alist_workspace_files(
        self,
        session_id: str,
        *,
        owner_id: str,
    ) -> list[SessionWorkspaceFile]:
        """List workspace files for an active owned Session."""
        chat_session = await self.aget_owned_session(session_id, owner_id=owner_id)
        files = PublicExecutionWorkspaceCapability.list_files(
            owner_id=owner_id,
            agent_id=chat_session.agent_id,
            session_id=session_id,
            mode='published',
        )
        return [
            SessionWorkspaceFile(
                path=file.path,
                name=file.name,
                size=file.size,
                media_type=file.media_type,
                modified_at=file.modified_at,
            )
            for file in files
        ]

    async def aread_workspace_file(
        self,
        session_id: str,
        *,
        owner_id: str,
        relative_path: str,
    ) -> tuple[SessionWorkspaceFile, bytes]:
        """Read one workspace file for an active owned Session."""
        chat_session = await self.aget_owned_session(session_id, owner_id=owner_id)
        file, content = PublicExecutionWorkspaceCapability.read_file(
            owner_id=owner_id,
            agent_id=chat_session.agent_id,
            session_id=session_id,
            relative_path=relative_path,
            mode='published',
        )
        return SessionWorkspaceFile(
            path=file.path,
            name=file.name,
            size=file.size,
            media_type=file.media_type,
            modified_at=file.modified_at,
        ), content

    async def aget_session(
        self,
        session_id: str,
        *,
        owner_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[SessionORM, list[TurnORM], int, str]:
        """读取 Session、关联 Agent 名称及 Turn 历史。"""
        chat_session = await self._sessions.aget_owned(session_id, owner_id)
        if chat_session is None:
            raise NotFoundError('session not found', code=_SESSION_NOT_FOUND)
        agent_names = await PublicAgentsCapability.alist_names(
            self._session,
            [chat_session.agent_id],
        )
        if chat_session.agent_id not in agent_names:
            raise NotFoundError('session not found', code=_SESSION_NOT_FOUND)
        normalized_page = max(page, 1)
        normalized_size = min(max(page_size, 1), 100)
        turns, total = await self._turns.alist_for_session(
            session_id,
            limit=normalized_size,
            offset=(normalized_page - 1) * normalized_size,
        )
        return chat_session, turns, total, agent_names[chat_session.agent_id]

    async def adelete_session(self, session_id: str, *, owner_id: str) -> None:
        """软删除当前用户拥有的 Session。"""
        chat_session = await self._sessions.aget_owned(session_id, owner_id)
        if chat_session is None:
            raise NotFoundError('session not found', code=_SESSION_NOT_FOUND)
        if await self._turns.aget_running(session_id) is not None:
            raise ConflictError('session has a running turn', code=_SESSION_BUSY)
        chat_session.deleted_at = now_ms()
        chat_session.updated_at = chat_session.deleted_at


def _query_title(query: Mapping[str, Any]) -> str | None:
    blocks = query.get('blocks', [])
    if not isinstance(blocks, list):
        return None
    text_parts: list[str] = []
    file_names: list[str] = []
    for block in blocks:
        if not isinstance(block, Mapping):
            continue
        if block.get('type') == 'text':
            text = str(block.get('text', '')).strip()
            if text:
                text_parts.append(text)
        elif block.get('type') in {'file', 'image'}:
            name = str(block.get('name', '')).strip()
            if name:
                file_names.append(name)
    return ''.join(text_parts)[:200] or '、'.join(file_names)[:200] or None
