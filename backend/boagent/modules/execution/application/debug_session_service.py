"""Redis-backed debug session and turn state."""

from dataclasses import dataclass
import json
from typing import Any

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.cache import RedisClient

_DEBUG_SESSION_TTL_SECONDS = 24 * 60 * 60
_DEBUG_SESSION_NOT_FOUND = 40470
_DEBUG_SESSION_BUSY = 40970


@dataclass(frozen=True, slots=True)
class DebugSessionRecord:
    """Server-issued Redis debug session identity."""

    session_id: str
    owner_id: str
    agent_id: str
    created_at: int
    updated_at: int


@dataclass(frozen=True, slots=True)
class DebugTurnRecord:
    """Normalized Redis debug turn record."""

    turn_id: str
    session_id: str
    turn_index: int
    status: str
    query: dict[str, Any]
    answer: dict[str, Any] | None
    attachments: list[dict[str, Any]]


@dataclass(frozen=True, slots=True)
class DebugTurnContext:
    """Debug session, newly created turn, and completed history."""

    session: DebugSessionRecord
    turn: DebugTurnRecord
    history: list[DebugTurnRecord]


class DebugSessionService:
    """Persist isolated debug conversations as JSON with a bounded Redis TTL."""

    def __init__(self, cache: RedisClient | None = None) -> None:
        self._cache = cache or RedisClient()

    async def acreate_session(
        self,
        *,
        owner_id: str,
        agent_id: str,
    ) -> DebugSessionRecord:
        """Create a server-issued owner-scoped Redis session."""
        timestamp = now_ms()
        session_id = new_id('debugsession')
        payload: dict[str, Any] = {
            'session_id': session_id,
            'owner_id': owner_id,
            'agent_id': agent_id,
            'created_at': timestamp,
            'updated_at': timestamp,
            'turns': [],
            'pending_attachments': [],
            'conversation_type': 'debug',
        }
        await self._save_session(session_id, payload)
        return _session_record(payload)

    async def aget_or_create_session(
        self,
        session_id: str | None,
        *,
        owner_id: str,
        agent_id: str,
    ) -> DebugSessionRecord:
        """Validate a Redis session or create it on first use."""
        if session_id is None:
            return await self.acreate_session(owner_id=owner_id, agent_id=agent_id)
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        return _session_record(payload)

    async def arecord_pending_attachment(
        self,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        attachment: dict[str, Any],
    ) -> None:
        """Track an uploaded Debug file until it is attached to a submitted turn."""
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        pending = payload.setdefault('pending_attachments', [])
        if all(item.get('file_id') != attachment.get('file_id') for item in pending):
            pending.append(attachment)
        payload['updated_at'] = now_ms()
        await self._save_session(session_id, payload)

    async def aget_attachment_snapshots(
        self,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        file_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Resolve reusable file metadata from this owner's Redis debug session."""
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        wanted = set(file_ids)
        found: dict[str, dict[str, Any]] = {}
        candidates = [
            *payload.get('pending_attachments', []),
            *[
                attachment
                for turn in payload['turns']
                for attachment in turn.get('attachments', [])
            ],
        ]
        for attachment in candidates:
            if attachment.get('file_id') in wanted:
                found[str(attachment['file_id'])] = dict(attachment)
        if len(found) != len(wanted):
            raise NotFoundError('attachment not found', code=_DEBUG_SESSION_NOT_FOUND)
        return found

    async def aprepare_turn(
        self,
        *,
        session_id: str | None,
        owner_id: str,
        agent_id: str,
        query: dict[str, Any],
        history_turns: int,
        attachments: list[dict[str, Any]],
    ) -> DebugTurnContext:
        """Append a running turn and return the latest completed history window."""
        if session_id is None:
            session = await self.acreate_session(owner_id=owner_id, agent_id=agent_id)
            session_id = session.session_id
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        turns = payload['turns']
        if any(turn.get('status') == 'running' for turn in turns):
            raise ConflictError('debug session has a running turn', code=_DEBUG_SESSION_BUSY)
        timestamp = now_ms()
        turn_payload: dict[str, Any] = {
            'turn_id': new_id('debugturn'),
            'session_id': session_id,
            'turn_index': max((int(item['turn_index']) for item in turns), default=0) + 1,
            'status': 'running',
            'query': query,
            'messages': [
                {
                    'message_id': new_id('msg'),
                    'role': 'user',
                    'blocks': query.get('blocks', []),
                    'created_at': timestamp,
                },
            ],
            'attachments': attachments,
            'answer': None,
            'persistence_status': 'redis_only',
        }
        completed = [item for item in turns if item.get('status') == 'completed']
        bounded_history = completed[-max(0, history_turns):] if history_turns > 0 else []
        payload['turns'] = [*turns, turn_payload]
        payload['updated_at'] = timestamp
        await self._save_session(session_id, payload)
        await self._cache.aset(
            _turn_key(turn_payload['turn_id']),
            session_id,
            ex=_DEBUG_SESSION_TTL_SECONDS,
        )
        return DebugTurnContext(
            session=_session_record(payload),
            turn=_turn_record(turn_payload),
            history=[_turn_record(item) for item in bounded_history],
        )

    async def aget_history(
        self,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
    ) -> tuple[DebugSessionRecord, list[DebugTurnRecord]]:
        """Load an owner's Redis debug transcript for UI restoration."""
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        return _session_record(payload), [
            _turn_record(turn)
            for turn in payload['turns']
            if turn.get('status') != 'running'
        ]

    async def afinalize_turn(
        self,
        turn_id: str,
        *,
        status: str,
        answer: dict[str, Any] | None,
        assets: list[dict[str, Any]] | None = None,
    ) -> DebugTurnRecord:
        """Persist a terminal state in Redis."""
        session_id = await self._cache.aget(_turn_key(turn_id))
        if not isinstance(session_id, str):
            raise NotFoundError('debug turn not found', code=_DEBUG_SESSION_NOT_FOUND)
        payload = await self._load_session(session_id)
        for turn in payload['turns']:
            if turn.get('turn_id') == turn_id:
                if turn.get('status') != 'running':
                    return _turn_record(turn)
                turn['status'] = status
                turn['answer'] = answer
                turn['assets'] = list(assets or []) or None
                turn['completed_at'] = now_ms()
                turn['messages'] = [
                    message
                    for message in turn.get('messages', [])
                    if message.get('role') != 'assistant'
                ]
                turn['messages'].append({
                    'message_id': f'{turn_id}:assistant',
                    'role': 'assistant',
                    'blocks': answer.get('blocks', []) if answer else [],
                    'created_at': turn['completed_at'],
                })
                payload['updated_at'] = now_ms()
                await self._save_session(session_id, payload)
                return _turn_record(turn)
        raise NotFoundError('debug turn not found', code=_DEBUG_SESSION_NOT_FOUND)

    async def aget_generated_asset(
        self,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
        asset_id: str,
    ) -> dict[str, Any]:
        """在已授权的 Redis debug 会话中解析生成资产。"""
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        for turn in payload['turns']:
            for asset in turn.get('assets') or []:
                if not isinstance(asset, dict) or asset.get('asset_id') != asset_id:
                    continue
                if (
                    asset.get('owner_id') != owner_id
                    or asset.get('agent_id') != agent_id
                    or not str(asset.get('object_key', '')).startswith('boagent/images/')
                ):
                    raise NotFoundError('asset not found', code=40460)
                return dict(asset)
        raise NotFoundError('asset not found', code=40460)

    async def areset_session(
        self,
        session_id: str,
        *,
        owner_id: str,
        agent_id: str,
    ) -> None:
        """Delete Redis session state without deleting Debug S3 objects."""
        payload = await self._load_session(session_id)
        self._validate_scope(payload, owner_id=owner_id, agent_id=agent_id)
        turn_ids = [str(turn['turn_id']) for turn in payload['turns']]
        keys = [_session_key(session_id), *[_turn_key(turn_id) for turn_id in turn_ids]]
        await self._cache.adelete(*keys)

    async def _load_session(self, session_id: str) -> dict[str, Any]:
        raw = await self._cache.aget(_session_key(session_id))
        if not isinstance(raw, str):
            raise NotFoundError('debug session not found', code=_DEBUG_SESSION_NOT_FOUND)
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise NotFoundError('debug session not found', code=_DEBUG_SESSION_NOT_FOUND) from exc
        if not isinstance(payload, dict) or not isinstance(payload.get('turns'), list):
            raise NotFoundError('debug session not found', code=_DEBUG_SESSION_NOT_FOUND)
        return payload

    async def _save_session(self, session_id: str, payload: dict[str, Any]) -> None:
        await self._cache.aset(
            _session_key(session_id),
            json.dumps(payload, ensure_ascii=False),
            ex=_DEBUG_SESSION_TTL_SECONDS,
        )

    @staticmethod
    def _validate_scope(payload: dict[str, Any], *, owner_id: str, agent_id: str) -> None:
        if payload.get('owner_id') != owner_id or payload.get('agent_id') != agent_id:
            raise NotFoundError('debug session not found', code=_DEBUG_SESSION_NOT_FOUND)


def _session_key(session_id: str) -> str:
    return f'agent:debug:session:{session_id}'


def _turn_key(turn_id: str) -> str:
    return f'agent:debug:turn:{turn_id}'


def _session_record(payload: dict[str, Any]) -> DebugSessionRecord:
    return DebugSessionRecord(
        session_id=str(payload['session_id']),
        owner_id=str(payload['owner_id']),
        agent_id=str(payload['agent_id']),
        created_at=int(payload['created_at']),
        updated_at=int(payload['updated_at']),
    )


def _turn_record(payload: dict[str, Any]) -> DebugTurnRecord:
    return DebugTurnRecord(
        turn_id=str(payload['turn_id']),
        session_id=str(payload['session_id']),
        turn_index=int(payload['turn_index']),
        status=str(payload['status']),
        query=payload['query'],
        answer=payload.get('answer'),
        attachments=payload.get('attachments', []),
    )


__all__ = ['DebugSessionService', 'DebugTurnContext', 'DebugTurnRecord', 'DebugSessionRecord']
