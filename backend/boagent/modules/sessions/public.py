"""Session 与 Turn 的对外能力。"""

from collections.abc import Mapping
from collections.abc import Sequence
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.cache import RedisClient
from boagent.modules.sessions.domain.errors import error_message as error_message_for_code
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.infrastructure.repo import SessionRepository
from boagent.modules.sessions.infrastructure.repo import TurnRepository


class PublicSessionsCapability:
    """供 execution 使用的 Session 与 Turn 资产端口。"""

    @classmethod
    async def stage_turn_message(
        cls,
        cache: RedisClient,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        turn_id: str,
        turn_index: int,
        query: dict[str, Any],
        attachments: list[dict[str, Any]],
    ) -> None:
        """Stage one published turn using the shared Redis conversation schema."""
        timestamp = now_ms()
        key = f'agent:conversation:session:{session_id}'
        raw = await cache.aget(key)
        payload = json.loads(raw) if isinstance(raw, str) else {
            'session_id': session_id,
            'owner_id': owner_id,
            'agent_id': agent_id,
            'conversation_type': 'published',
            'created_at': timestamp,
            'updated_at': timestamp,
            'turns': [],
        }
        if payload.get('owner_id') != owner_id or payload.get('agent_id') != agent_id:
            raise NotFoundError('session not found', code=40420)
        message = {
            'message_id': f'{turn_id}:user',
            'role': 'user',
            'blocks': query.get('blocks', []),
            'created_at': timestamp,
        }
        turns = [turn for turn in payload['turns'] if turn.get('turn_id') != turn_id]
        turns.append({
            'turn_id': turn_id,
            'session_id': session_id,
            'turn_index': turn_index,
            'status': 'running',
            'query': query,
            'answer': None,
            'attachments': attachments,
            'messages': [message],
            'persistence_status': 'staged',
        })
        payload['turns'] = sorted(turns, key=lambda turn: int(turn['turn_index']))
        payload['updated_at'] = timestamp
        await cache.aset(key, json.dumps(payload, ensure_ascii=False), ex=24 * 60 * 60)

    @classmethod
    async def finalize_staged_turn(
        cls,
        cache: RedisClient,
        *,
        session_id: str,
        turn_id: str,
        status: str,
        answer: dict[str, Any],
    ) -> None:
        """Append the assistant message and update a staged published turn."""
        key = f'agent:conversation:session:{session_id}'
        raw = await cache.aget(key)
        if not isinstance(raw, str):
            return
        payload = json.loads(raw)
        for turn in payload.get('turns', []):
            if turn.get('turn_id') != turn_id:
                continue
            timestamp = now_ms()
            turn['status'] = status
            turn['answer'] = answer
            turn['completed_at'] = timestamp
            turn['messages'] = [
                message
                for message in turn.get('messages', [])
                if message.get('role') != 'assistant'
            ]
            turn['messages'].append({
                'message_id': f'{turn_id}:assistant',
                'role': 'assistant',
                'blocks': answer.get('blocks', []),
                'created_at': timestamp,
            })
            turn['persistence_status'] = 'staged'
            payload['updated_at'] = timestamp
            await cache.aset(key, json.dumps(payload, ensure_ascii=False), ex=24 * 60 * 60)
            return

    @classmethod
    async def mark_staged_turn_persisted(
        cls,
        cache: RedisClient,
        *,
        session_id: str,
        turn_id: str,
    ) -> None:
        """Mark a staged turn after the request UoW commits successfully."""
        key = f'agent:conversation:session:{session_id}'
        raw = await cache.aget(key)
        if not isinstance(raw, str):
            return
        payload = json.loads(raw)
        for turn in payload.get('turns', []):
            if turn.get('turn_id') == turn_id:
                turn['persistence_status'] = 'persisted'
                await cache.aset(key, json.dumps(payload, ensure_ascii=False), ex=24 * 60 * 60)
                return

    @classmethod
    async def create_session_for_attachments(
        cls,
        session: AsyncSession,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str | None = None,
    ) -> str:
        """Create an empty owner-scoped Session before first attachment upload."""
        timestamp = now_ms()
        chat_session = SessionORM(
            session_id=session_id or new_id('session'),
            owner_id=owner_id,
            agent_id=agent_id,
            title=None,
            created_at=timestamp,
            updated_at=timestamp,
        )
        await SessionRepository(session).asave(chat_session)
        return chat_session.session_id

    @classmethod
    async def validate_owned_session(
        cls,
        session: AsyncSession,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> SessionORM:
        """Validate an active Session belongs to the owner and Agent."""
        chat_session = await SessionRepository(session).aget_owned(session_id, owner_id)
        if chat_session is None or chat_session.agent_id != agent_id:
            raise NotFoundError('session not found', code=40420)
        return chat_session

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
        attachments: list[dict[str, Any]] | None = None,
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
            if chat_session.title is None:
                chat_session.title = cls.query_title(query)
        else:
            chat_session = SessionORM(
                session_id=new_id('session'),
                owner_id=owner_id,
                agent_id=agent_id,
                title=cls.query_title(query),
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
            attachments=attachments,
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
        assets: list[dict[str, Any]] | None = None,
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
        turn.assets = list(assets or []) or None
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
    async def find_attachment_object_keys(
        cls,
        session: AsyncSession,
        object_keys: Sequence[str],
    ) -> set[str]:
        """Return object keys referenced by any retained formal Turn JSON."""
        if not object_keys:
            return set()
        result = await session.execute(
            select(TurnORM.attachments)
            .join(SessionORM, SessionORM.session_id == TurnORM.session_id)
            .where(
                TurnORM.attachments.is_not(None),
                SessionORM.deleted_at.is_(None),
            ),
        )
        candidates = set(object_keys)
        retained: set[str] = set()
        for entries in result.scalars().all():
            for entry in entries or []:
                object_key = entry.get('object_key') if isinstance(entry, Mapping) else None
                if object_key in candidates:
                    retained.add(object_key)
        return retained

    @classmethod
    async def get_attachment_snapshots(
        cls,
        session: AsyncSession,
        *,
        session_id: str,
        owner_id: str,
        file_ids: Sequence[str],
    ) -> dict[str, dict[str, Any]]:
        """Resolve reusable attachment metadata from owned formal Turns."""
        chat_session = await SessionRepository(session).aget_owned(session_id, owner_id)
        if chat_session is None:
            raise NotFoundError('session not found', code=40420)
        if not file_ids:
            return {}
        result = await session.execute(
            select(TurnORM).where(TurnORM.session_id == session_id),
        )
        turns = result.scalars().all()
        wanted = set(file_ids)
        output: dict[str, dict[str, Any]] = {}
        for turn in turns:
            for entry in turn.attachments or []:
                if isinstance(entry, Mapping) and entry.get('file_id') in wanted:
                    output[str(entry['file_id'])] = dict(entry)
        if len(output) != len(wanted):
            raise NotFoundError('attachment not found', code=40460)
        return output

    @classmethod
    async def get_generated_asset(
        cls,
        session: AsyncSession,
        *,
        session_id: str,
        owner_id: str,
        agent_id: str,
        asset_id: str,
    ) -> dict[str, Any]:
        """在用户可访问的 Session Turn assets 中解析生成资产。"""
        chat_session = await SessionRepository(session).aget_owned(session_id, owner_id)
        if chat_session is None or chat_session.agent_id != agent_id:
            raise NotFoundError('asset not found', code=40460)
        turns = await TurnRepository(session).alist_for_context(session_id, 10_000)
        for turn in turns:
            for asset in turn.assets or []:
                if not isinstance(asset, Mapping) or asset.get('asset_id') != asset_id:
                    continue
                if (
                    asset.get('owner_id') != owner_id
                    or asset.get('agent_id') != agent_id
                    or not str(asset.get('object_key', '')).startswith('boagent/images/')
                ):
                    raise NotFoundError('asset not found', code=40460)
                return dict(asset)
        raise NotFoundError('asset not found', code=40460)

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
    def query_title(query: dict[str, Any]) -> str | None:
        """提取首条消息文本或附件文件名，用于 Session 标题。"""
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
        return (''.join(text_parts)[:200] or '、'.join(file_names)[:200] or None)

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
