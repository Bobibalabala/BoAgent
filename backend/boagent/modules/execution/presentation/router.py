"""Agent turn SSE 路由。"""

import asyncio
import json
import logging
import re
from collections.abc import AsyncIterator
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Query
from fastapi import Request
from fastapi.responses import Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import ok
from boagent.core.infra.cache import RedisClient
from boagent.core.infra.database import UnitOfWork
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.presentation.deps import get_agent_service
from boagent.modules.execution.application.debug_session_service import DebugSessionService
from boagent.modules.execution.application.turn_service import TurnService
from boagent.modules.execution.application.image_generation import ImageGenerationContext
from boagent.modules.execution.infrastructure.spec_paths import AgentSpecPaths
from boagent.modules.execution.presentation.deps import get_turn_service
from boagent.modules.execution.presentation.schemas import TurnEventEnvelope
from boagent.modules.execution.presentation.schemas import TurnRequest
from boagent.modules.execution.presentation.schemas import WorkspaceFileSchema
from boagent.modules.execution.presentation.schemas import WorkspaceFilesResponse
from boagent.modules.execution.presentation.schemas import encode_sse
from boagent.modules.execution.presentation.schemas import now_timestamp
from boagent.modules.shared import PublicAttachmentsCapability
from boagent.modules.shared import PublicDebugSessionsCapability
from boagent.modules.shared import PublicExecutionWorkspaceCapability
from boagent.modules.shared import PublicSessionsCapability
from boagent.modules.sessions.domain.errors import TURN_EXECUTION_FAILED
from boagent.modules.sessions.domain.errors import error_message
from boagent.modules.users.presentation.deps import get_current_user

def _safe_image_blocks(value: Any) -> list[dict[str, str]]:
    """从工具结果中提取平台安全的 image block。"""
    parsed = value
    if isinstance(parsed, str):
        try:
            parsed = json.loads(parsed)
        except json.JSONDecodeError:
            return []
    values = parsed if isinstance(parsed, list) else [parsed]
    blocks: list[dict[str, str]] = []
    for item in values:
        if not isinstance(item, Mapping) or item.get('type') != 'image':
            continue
        asset_id = item.get('asset_id')
        if not isinstance(asset_id, str) or not asset_id:
            continue
        blocks.append({
            'type': 'image',
            'asset_id': asset_id,
            'filename': str(item.get('filename') or 'generated.png'),
            'mime_type': str(item.get('mime_type') or 'image/png'),
        })
    return blocks


logger = logging.getLogger(__name__)
router = APIRouter(prefix='/api/v1/agents', tags=['agent-execution'])

_SKILL_UNAVAILABLE_MESSAGE = '当前 Skill 暂时不可用，请稍后重试。'
_SKILL_RESOURCE_NOT_FOUND_MARKERS = (
    'resource not found',
    'resource_not_found',
)
_SKILL_PROTOCOL_MARKERS = (
    'skills://',
    'skills__list',
    'tools.skills__list',
)


def _is_skill_protocol_candidate(content: str) -> bool:
    """Return whether content may contain an external Skill protocol payload."""
    lowered = content.lower()
    return any(marker in lowered for marker in _SKILL_PROTOCOL_MARKERS)


def _is_skill_error_candidate(content: str) -> bool:
    """Return whether content contains a recognizable Skill error payload."""
    lowered = content.lower()
    return (
        any(marker in lowered for marker in _SKILL_RESOURCE_NOT_FOUND_MARKERS)
        and any(marker in lowered for marker in _SKILL_PROTOCOL_MARKERS)
    )


def _normalize_skill_error(
    content: str,
    *,
    session_id: str,
    turn_id: str,
    message_id: str,
) -> tuple[str, bool]:
    """Hide recognizable external Skill resource errors from assistant output."""
    lowered = content.lower()
    protocol_positions = [
        position
        for marker in _SKILL_PROTOCOL_MARKERS
        if (position := lowered.find(marker)) >= 0
    ]
    not_found_positions = [
        position
        for marker in _SKILL_RESOURCE_NOT_FOUND_MARKERS
        if (position := lowered.find(marker)) >= 0
    ]
    if not protocol_positions or not not_found_positions:
        return content, False

    cleaned = content
    cleaned = re.sub(r'\{[^{}]*skills://.*?\}', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'Resource not found:.*?(?=\s+Call\b|$)', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r'Call (?:tools\.)?skills__list\([^\n]*\)(?:\s+again\b[^.!?]*)?',
        '',
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' .')
    cleaned = f'{cleaned} {_SKILL_UNAVAILABLE_MESSAGE}' if cleaned else _SKILL_UNAVAILABLE_MESSAGE
    logger.error(
        'suppressed internal Skill resource error in assistant output',
        extra={
            'session_id': session_id,
            'turn_id': turn_id,
            'message_id': message_id,
            'error_class': 'skill_resource_not_found',
        },
    )
    return cleaned or _SKILL_UNAVAILABLE_MESSAGE, True


def _append_assistant_content(
    current: str,
    incoming: str,
    *,
    session_id: str,
    turn_id: str,
    message_id: str,
) -> tuple[str, str]:
    """Append assistant text while replacing a complete Skill error payload."""
    combined = current + incoming
    normalized, suppressed = _normalize_skill_error(
        combined,
        session_id=session_id,
        turn_id=turn_id,
        message_id=message_id,
    )
    if not suppressed:
        return combined, incoming
    if normalized.startswith(current):
        return normalized, normalized[len(current):]
    return normalized, normalized


@router.get('/{agent_id}/debug-sessions/{session_id}/workspace/files')
async def list_debug_workspace_files(
    agent_id: str,
    session_id: str,
    request: Request,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
) -> Envelope:
    """List files in an existing owned DebugSession workspace."""
    await agents.aget(agent_id, actor_id=user.user_id, is_admin=user.role == 'admin')
    debug_session, _ = await DebugSessionService(RedisClient()).aget_history(
        session_id,
        owner_id=user.user_id,
        agent_id=agent_id,
    )
    files = PublicExecutionWorkspaceCapability.list_files(
        owner_id=user.user_id,
        agent_id=agent_id,
        session_id=debug_session.session_id,
        mode='debug',
    )
    return ok(request, WorkspaceFilesResponse(files=[
        WorkspaceFileSchema(
            path=file.path,
            name=file.name,
            size=file.size,
            media_type=file.media_type,
            modified_at=file.modified_at,
        )
        for file in files
    ]).model_dump())


@router.get('/{agent_id}/debug-sessions/{session_id}/workspace/files/content')
async def get_debug_workspace_file(
    agent_id: str,
    session_id: str,
    request: Request,
    path: str = Query(min_length=1, max_length=4096),
    download: bool = False,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
) -> Response:
    """Read one file from an existing owned DebugSession workspace."""
    await agents.aget(agent_id, actor_id=user.user_id, is_admin=user.role == 'admin')
    debug_session, _ = await DebugSessionService(RedisClient()).aget_history(
        session_id,
        owner_id=user.user_id,
        agent_id=agent_id,
    )
    try:
        metadata, content = PublicExecutionWorkspaceCapability.read_file(
            owner_id=user.user_id,
            agent_id=agent_id,
            session_id=debug_session.session_id,
            mode='debug',
            relative_path=path,
        )
    except FileNotFoundError as exc:
        raise NotFoundError('workspace file not found', code=40470) from exc
    except ValueError as exc:
        raise BadRequestError('workspace file exceeds size limit', code=40070) from exc
    return _workspace_file_response(
        WorkspaceFileSchema(
            path=metadata.path,
            name=metadata.name,
            size=metadata.size,
            media_type=metadata.media_type,
            modified_at=metadata.modified_at,
        ),
        content,
        download=download,
    )


def _workspace_file_response(
    metadata: WorkspaceFileSchema,
    content: bytes,
    *,
    download: bool,
) -> Response:
    """Return a bounded file with safe inline or attachment headers."""
    allowed_inline = metadata.media_type in {
        'text/plain',
        'text/markdown',
        'text/csv',
        'image/png',
        'image/jpeg',
        'image/webp',
    }
    safe_name = metadata.name.replace('\\r', '').replace('\\n', '').replace('"', '') or 'download'
    fallback_name = ''.join(character if 32 <= ord(character) < 127 else '_' for character in safe_name)
    disposition = 'inline' if allowed_inline and not download else 'attachment'
    return Response(
        content=content,
        media_type=metadata.media_type if allowed_inline and not download else 'application/octet-stream',
        headers={
            'Cache-Control': 'private, no-store',
            'Content-Disposition': (
                f'{disposition}; filename="{fallback_name}"; '
                f"filename*=UTF-8''{quote(safe_name)}"
            ),
            'X-Content-Type-Options': 'nosniff',
        },
    )


@router.get('/{agent_id}/debug-sessions/{session_id}')
async def get_debug_session(
    agent_id: str,
    session_id: str,
    request: Request,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
) -> Envelope:
    """Restore an owner's isolated Redis debug transcript."""
    await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    debug_session, turns = await PublicDebugSessionsCapability.get_history(
        RedisClient(),
        session_id,
        owner_id=user.user_id,
        agent_id=agent_id,
    )
    safe_turns = [
        {
            'turn_id': turn.turn_id,
            'turn_index': turn.turn_index,
            'status': turn.status,
            'query': turn.query,
            'attachments': [
                {
                    key: entry[key]
                    for key in ('file_id', 'session_id', 'filename', 'mime_type', 'size', 'block_index')
                    if key in entry
                }
                for entry in turn.attachments
            ],
            'answer': turn.answer,
        }
        for turn in turns
    ]
    return ok(request, {'session_id': debug_session.session_id, 'turns': safe_turns})


@router.delete('/{agent_id}/debug-sessions/{session_id}')
async def reset_debug_session(
    agent_id: str,
    session_id: str,
    request: Request,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
) -> Envelope:
    """Reset an isolated owner-scoped debug session."""
    await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    await PublicDebugSessionsCapability.reset_session(
        RedisClient(),
        session_id,
        owner_id=user.user_id,
        agent_id=agent_id,
    )
    return ok(request, {'session_id': session_id, 'reset': True})


@router.post('/{agent_id}/turn/debug')
async def debug_turn(
    agent_id: str,
    data: TurnRequest,
    request: Request,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
    turns: TurnService = Depends(get_turn_service),
) -> StreamingResponse:
    """执行 draft Agent 调试 turn 并返回 SSE。"""
    agent = await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    spec_path = AgentSpecPaths().draft(agent_id)
    return _stream_response(
        request=request,
        turn_service=turns,
        agent_id=agent_id,
        spec_path=str(spec_path),
        data=data,
        mode='debug',
        default_version='draft',
        user_id=user.user_id,
        db_session=request.state.uow.session,
    )


@router.post('/{agent_id}/turn/stream')
async def stream_turn(
    agent_id: str,
    data: TurnRequest,
    request: Request,
    user: Any = Depends(get_current_user),
    agents: AgentService = Depends(get_agent_service),
    turns: TurnService = Depends(get_turn_service),
) -> StreamingResponse:
    """执行 Agent turn 并以 SSE 返回公开事件。"""
    agent = await agents.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    if not agent.enabled:
        raise ConflictError('agent is disabled', code=40911)
    if not agent.published_version:
        raise ConflictError('agent has no published version', code=40912)
    if data.version == 'draft':
        raise ConflictError('stream only supports published spec', code=40913)
    spec_path = AgentSpecPaths().published(agent_id)
    return _stream_response(
        request=request,
        turn_service=turns,
        agent_id=agent_id,
        spec_path=str(spec_path),
        data=data,
        mode='stream',
        default_version='published',
        user_id=user.user_id,
        db_session=request.state.uow.session,
        published_version_id=agent.published_version,
    )


def _stream_response(
    *,
    request: Request,
    turn_service: TurnService,
    agent_id: str,
    spec_path: str,
    data: TurnRequest,
    mode: str,
    default_version: str,
    user_id: str | None = None,
    db_session: AsyncSession | None = None,
    published_version_id: str | None = None,
) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        ordered_blocks = tuple(data.normalized_blocks())
        attachment_positions = dict(data.attachment_positions())
        message = data.text_content()
        if mode == 'stream' and db_session is not None:
            turn, spec, messages, workspace = await turn_service.create_published_context(
                db_session=db_session,
                owner_id=user_id or '',
                agent_id=agent_id,
                agent_version_id=published_version_id or '',
                spec_path=spec_path,
                message=message,
                session_id=data.session_id,
                turn_id=data.turn_id,
                blocks=ordered_blocks,
                attachment_positions=attachment_positions,
            )
        elif mode == 'debug' and hasattr(turn_service, 'create_debug_context'):
            turn, spec, messages, workspace = await turn_service.create_debug_context(
                owner_id=user_id or '',
                agent_id=agent_id,
                spec_path=spec_path,
                message=message,
                session_id=data.session_id,
                blocks=ordered_blocks,
                attachment_ids=tuple(data.ordered_attachment_ids()),
                attachment_positions=attachment_positions,
            )
        elif db_session is None and not data.ordered_attachment_ids():
            turn, spec, messages, workspace = turn_service.create_context(
                agent_id=agent_id,
                spec_path=spec_path,
                message=message,
                session_id=data.session_id,
                turn_id=data.turn_id,
                mode=mode,
                owner_id=user_id,
                blocks=ordered_blocks,
            )
        else:
            raise BadRequestError('turn session is unavailable', code=40064)
        request_state = getattr(request, 'state', None)
        uow = getattr(request_state, 'uow', None)
        if mode == 'stream' and uow is not None:

            async def record_commit_outcome(committed: bool) -> None:
                if committed:
                    await PublicSessionsCapability.mark_staged_turn_persisted(
                        RedisClient(),
                        session_id=turn.session_id,
                        turn_id=turn.turn_id,
                    )
                else:
                    logger.error(
                        'published turn was staged in Redis but database commit failed',
                        extra={'session_id': turn.session_id, 'turn_id': turn.turn_id},
                    )

            uow.aon_commit(record_commit_outcome)
        seq = 0
        answer_text = ''
        tool_calls: dict[str, dict[str, Any]] = {}
        message_texts: dict[str, str] = {}
        final_usage: dict[str, Any] | None = None
        assets: list[dict[str, Any]] = []
        image_blocks: list[dict[str, Any]] = []

        def register_asset(asset: dict[str, Any]) -> None:
            assets.append(asset)

        def encode(kind: str, payload: dict[str, Any]) -> str:
            nonlocal seq
            seq += 1
            event_id = f'{turn.turn_id}:{seq}'
            return encode_sse(
                event=TurnEventEnvelope(
                    event_id=event_id,
                    turn_id=turn.turn_id,
                    session_id=turn.session_id,
                    event_seq=seq,
                    kind=kind,
                    data=payload,
                    timestamp=now_timestamp(),
                ),
            )

        assembly = None
        try:
            image_context_factory = getattr(turn_service, 'image_generation_context', None)
            image_editing_context_factory = getattr(turn_service, 'image_editing_context', None)
            image_context = (
                image_context_factory(
                    owner_id=user_id,
                    agent_id=agent_id,
                    register_asset=register_asset,
                )
                if image_context_factory is not None
                else None
            )
            image_editing_context = (
                image_editing_context_factory(
                    db_session=db_session,
                    owner_id=user_id or '',
                    agent_id=agent_id,
                    session_id=turn.session_id,
                    mode=mode,
                    register_asset=register_asset,
                )
                if image_editing_context_factory is not None
                else None
            )
            try:
                if workspace is not None:
                    assembly = await turn_service.aassemble(
                        spec,
                        workspace=workspace,
                        image_generation_context=image_context,
                        image_editing_context=image_editing_context,
                    )
                else:
                    assembly = await turn_service.aassemble(
                        spec,
                        image_generation_context=image_context,
                        image_editing_context=image_editing_context,
                    )
            except TypeError as exc:
                if 'image_generation_context' not in str(exc) and 'image_editing_context' not in str(exc):
                    raise
                assembly = (
                    await turn_service.aassemble(spec, workspace=workspace)
                    if workspace is not None
                    else await turn_service.aassemble(spec)
                )
            yield encode(
                'turn.started',
                {
                    'agent_id': agent_id,
                    'agent_type': assembly.agent_type,
                    'version': data.version or default_version,
                    'session_id': turn.session_id,
                    'turn_id': turn.turn_id,
                },
            )
            message_id: str | None = None
            raw_message_texts: dict[str, str] = {}
            message_texts: dict[str, str] = {}
            suppressed_messages: set[str] = set()
            buffered_protocol_messages: set[str] = set()
            logged_skill_errors: set[str] = set()
            async for runtime_event in assembly.runtime.astream(messages):
                payload = dict(runtime_event.data)
                if runtime_event.kind == 'message.started':
                    message_id = str(payload.get('message_id') or new_id('msg'))
                    raw_message_texts.setdefault(message_id, '')
                    message_texts.setdefault(message_id, '')
                    yield encode('message.started', {'message_id': message_id, 'role': 'assistant'})
                elif runtime_event.kind == 'message.delta':
                    message_id = str(payload.pop('message_id', None) or message_id or new_id('msg'))
                    raw_message_text = raw_message_texts.setdefault(message_id, '')
                    message_text = message_texts.setdefault(message_id, '')
                    tool_deltas = tuple(payload.pop('tool_call_deltas', ()))
                    usage = payload.pop('usage', None)
                    if tool_deltas:
                        message_texts.pop(message_id, None)
                        for tool_delta in tool_deltas:
                            if not tool_delta.call_id:
                                continue
                            call_id = tool_delta.call_id
                            call = tool_calls.setdefault(call_id, {
                                'call_id': call_id,
                                'name': tool_delta.name,
                                'arguments': '',
                                'result': None,
                                'status': 'streaming',
                            })
                            if tool_delta.name:
                                call['name'] = tool_delta.name
                            call['arguments'] += tool_delta.arguments_delta
                            yield encode(
                                'tool.call.delta',
                                {
                                    'message_id': message_id,
                                    'tool_call_id': call_id,
                                    'index': tool_delta.index,
                                    'name': tool_delta.name,
                                    'arguments_delta': tool_delta.arguments_delta,
                                },
                            )
                        if not message_text and message_id in message_texts:
                            message_texts.pop(message_id, None)
                    else:
                        incoming_text = str(payload.get('content_delta', ''))
                        reasoning_delta = str(payload.get('reasoning_delta', ''))
                        raw_message_text += incoming_text
                        raw_message_texts[message_id] = raw_message_text
                        normalized_message_text, suppressed = _normalize_skill_error(
                            raw_message_text,
                            session_id=turn.session_id,
                            turn_id=turn.turn_id,
                            message_id=message_id,
                        )
                        if suppressed:
                            logged_skill_errors.add(message_id)
                        if normalized_message_text != raw_message_text:
                            suppressed_messages.add(message_id)
                            buffered_protocol_messages.discard(message_id)
                        elif _is_skill_protocol_candidate(raw_message_text):
                            buffered_protocol_messages.add(message_id)
                        message_texts[message_id] = normalized_message_text
                        answer_text = ''.join(
                            content
                            for content in message_texts.values()
                        )
                        visible_delta = normalized_message_text[len(message_text):] if normalized_message_text.startswith(message_text) else normalized_message_text
                        if (visible_delta or reasoning_delta) and message_id not in buffered_protocol_messages:
                            payload['content_delta'] = visible_delta
                            payload['reasoning_delta'] = reasoning_delta
                            yield encode(
                                'message.delta',
                                {'message_id': message_id, 'role': 'assistant', **payload},
                            )
                    if usage:
                        final_usage = _usage_data(usage, final=False)
                        yield encode('usage', _usage_data(usage, final=False))
                elif runtime_event.kind in {'run.completed', 'turn.completed'}:
                    continue
                elif runtime_event.kind == 'tool.message':
                    tool_call_id = payload.get('tool_call_id')
                    if not isinstance(tool_call_id, str) or not tool_call_id:
                        continue
                    tool_payload = _tool_message(payload)
                    tool_payload['tool_call_id'] = tool_call_id
                    call = tool_calls.setdefault(tool_call_id, {
                        'call_id': tool_call_id,
                        'name': tool_payload.get('name'),
                        'arguments': {},
                    })
                    if tool_payload.get('name'):
                        call['name'] = tool_payload['name']
                    call['result'] = tool_payload.get('content')
                    call['status'] = tool_payload.get('status', 'completed')
                    content = tool_payload.get('content')
                    for image_block in _safe_image_blocks(content):
                        if not any(item.get('asset_id') == image_block['asset_id'] for item in image_blocks):
                            image_blocks.append(image_block)
                    yield encode('tool.message', tool_payload)
                elif runtime_event.kind == 'tool.call.started':
                    tool_call_id = payload.get('tool_call_id')
                    if not isinstance(tool_call_id, str) or not tool_call_id:
                        continue
                    call = tool_calls.setdefault(tool_call_id, {
                        'call_id': tool_call_id,
                        'name': payload.get('name'),
                        'arguments': {},
                        'result': None,
                        'status': 'running',
                    })
                    if payload.get('name'):
                        call['name'] = payload['name']
                    call['arguments'] = payload.get('input', call['arguments'])
                    call['status'] = 'running'
                    yield encode('tool.call.started', {
                        'message_id': payload.get('message_id') or message_id,
                        'tool_call_id': tool_call_id,
                        'name': payload.get('name'),
                        'input': payload.get('input'),
                    })
                else:
                    yield encode(runtime_event.kind, payload)
            answer = {
                'blocks': [
                    {'type': 'text', 'text': answer_text},
                    *image_blocks,
                ],
                'tool_calls': list(tool_calls.values()),
            }
            for completed_message_id, completed_content in message_texts.items():
                if not completed_content:
                    continue
                if completed_message_id in buffered_protocol_messages:
                    raw_content = raw_message_texts[completed_message_id]
                    normalized_content, suppressed = _normalize_skill_error(
                        raw_content,
                        session_id=turn.session_id,
                        turn_id=turn.turn_id,
                        message_id=completed_message_id,
                    )
                    if suppressed and completed_message_id not in logged_skill_errors:
                        logger.error(
                            'suppressed internal Skill resource error in assistant output',
                            extra={
                                'session_id': turn.session_id,
                                'turn_id': turn.turn_id,
                                'message_id': completed_message_id,
                                'error_class': 'skill_resource_not_found',
                            },
                        )
                        logged_skill_errors.add(completed_message_id)
                    if suppressed:
                        message_texts[completed_message_id] = normalized_content
                        completed_content = normalized_content
                        answer_text = ''.join(message_texts.values())
                    buffered_protocol_messages.discard(completed_message_id)
                    if not completed_content:
                        continue
                    yield encode(
                        'message.delta',
                        {
                            'message_id': completed_message_id,
                            'role': 'assistant',
                            'content_delta': completed_content,
                        },
                    )
                completion_payload: dict[str, Any] = {
                    'message_id': completed_message_id,
                    'role': 'assistant',
                    'content': completed_content,
                    'finish_reason': 'stop',
                }
                if completed_message_id == next(reversed(message_texts)):
                    completion_payload.update({
                        'blocks': answer['blocks'],
                        'tool_calls': answer['tool_calls'],
                    })
                yield encode('message.completed', completion_payload)
            if mode == 'stream' and db_session is not None:
                await PublicSessionsCapability.finalize_turn(
                    db_session,
                    turn.turn_id,
                    status='completed',
                    answer=answer,
                    assets=assets,
                    usage=final_usage,
                )
                await PublicSessionsCapability.finalize_staged_turn(
                    RedisClient(),
                    session_id=turn.session_id,
                    turn_id=turn.turn_id,
                    status='completed',
                    answer=answer,
                )
            elif mode == 'debug' and hasattr(turn_service, 'create_debug_context'):
                await PublicDebugSessionsCapability.finalize_turn(
                    RedisClient(),
                    turn.turn_id,
                    status='completed',
                    answer=answer,
                    assets=assets,
                )
            yield encode('turn.completed', {'status': 'completed', 'finish_reason': 'stop'})
        except asyncio.CancelledError:
            if mode == 'stream' and db_session is not None:
                await PublicSessionsCapability.finalize_turn(
                    db_session,
                    turn.turn_id,
                    status='cancelled',
                    answer={'blocks': [{'type': 'text', 'text': answer_text}], 'tool_calls': list(tool_calls.values())},
                    usage=final_usage,
                )
            elif mode == 'debug' and hasattr(turn_service, 'create_debug_context'):
                await PublicDebugSessionsCapability.finalize_turn(
                    RedisClient(),
                    turn.turn_id,
                    status='cancelled',
                    answer={'blocks': [{'type': 'text', 'text': answer_text}], 'tool_calls': list(tool_calls.values())},
                )
            raise
        except Exception:
            logger.exception(
                'Agent turn execution failed',
                extra={
                    'agent_id': agent_id,
                    'session_id': turn.session_id,
                    'turn_id': turn.turn_id,
                    'mode': mode,
                },
            )
            if mode == 'stream' and db_session is not None:
                await PublicSessionsCapability.finalize_turn(
                    db_session,
                    turn.turn_id,
                    status='failed',
                    answer={
                        'blocks': [{'type': 'text', 'text': answer_text}],
                        'tool_calls': list(tool_calls.values()),
                    },
                    usage=final_usage,
                    error_code=TURN_EXECUTION_FAILED,
                    error_message=error_message(TURN_EXECUTION_FAILED),
                )
            elif mode == 'debug' and hasattr(turn_service, 'create_debug_context'):
                await PublicDebugSessionsCapability.finalize_turn(
                    RedisClient(),
                    turn.turn_id,
                    status='failed',
                    answer={
                        'blocks': [{'type': 'text', 'text': answer_text}],
                        'tool_calls': list(tool_calls.values()),
                    },
                )
            yield encode(
                'turn.failed',
                {
                    'status': 'failed',
                    'error_code': TURN_EXECUTION_FAILED,
                    'message': error_message(TURN_EXECUTION_FAILED),
                },
            )
        finally:
            if assembly is not None:
                await assembly.aclose()

    return StreamingResponse(
        events(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache, no-transform',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',
        },
    )


def _usage_data(usage: Any, *, final: bool) -> dict[str, Any]:
    if isinstance(usage, Mapping):
        result = dict(usage)
    else:
        result = {
            'input_tokens': getattr(usage, 'input_tokens', None),
            'output_tokens': getattr(usage, 'output_tokens', None),
            'total_tokens': getattr(usage, 'total_tokens', None),
            'reasoning_tokens': getattr(usage, 'reasoning_tokens', None),
        }
    result['final'] = final
    return result


def _tool_message(payload: dict[str, Any]) -> dict[str, Any]:
    message = payload.get('message')
    if message is None:
        return payload
    return {
        'message_id': new_id('msg'),
        'tool_call_id': getattr(message, 'tool_call_id', None),
        'name': getattr(message, 'name', None),
        'content': getattr(message, 'content', ''),
        'status': 'completed',
    }
