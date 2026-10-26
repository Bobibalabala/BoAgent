"""Agent turn SSE 路由。"""

import asyncio
import logging
from collections.abc import AsyncIterator
from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.presentation.deps import get_agent_service
from boagent.modules.execution.application.turn_service import TurnService
from boagent.modules.execution.infrastructure.spec_paths import AgentSpecPaths
from boagent.modules.execution.presentation.deps import get_turn_service
from boagent.modules.execution.presentation.schemas import TurnEventEnvelope
from boagent.modules.execution.presentation.schemas import TurnRequest
from boagent.modules.execution.presentation.schemas import encode_sse
from boagent.modules.execution.presentation.schemas import now_timestamp
from boagent.modules.sessions.domain.errors import TURN_EXECUTION_FAILED
from boagent.modules.sessions.domain.errors import error_message
from boagent.modules.sessions.public import PublicSessionsCapability
from boagent.modules.users.presentation.deps import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix='/api/v1/agents', tags=['agent-execution'])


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
        if mode == 'stream' and db_session is not None:
            turn, spec, messages, workspace = await turn_service.create_published_context(
                db_session=db_session,
                owner_id=user_id or '',
                agent_id=agent_id,
                agent_version_id=published_version_id or '',
                spec_path=spec_path,
                message=data.message,
                session_id=data.session_id,
                turn_id=data.turn_id,
            )
        else:
            turn, spec, messages, workspace = turn_service.create_context(
                agent_id=agent_id,
                spec_path=spec_path,
                message=data.message,
                session_id=data.session_id,
                turn_id=data.turn_id,
                mode=mode,
                owner_id=user_id,
            )
        seq = 0
        answer_text = ''
        tool_calls: dict[str, dict[str, Any]] = {}
        message_texts: dict[str, str] = {}
        final_usage: dict[str, Any] | None = None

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
                },
            )
            message_id: str | None = None
            message_texts: dict[str, str] = {}
            async for runtime_event in assembly.runtime.astream(messages):
                payload = dict(runtime_event.data)
                if runtime_event.kind == 'message.started':
                    message_id = str(payload.get('message_id') or new_id('msg'))
                    message_texts.setdefault(message_id, '')
                    yield encode('message.started', {'message_id': message_id, 'role': 'assistant'})
                elif runtime_event.kind == 'message.delta':
                    message_id = str(payload.pop('message_id', None) or message_id or new_id('msg'))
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
                        message_text += str(payload.get('content_delta', ''))
                        message_texts[message_id] = message_text
                        answer_text += str(payload.get('content_delta', ''))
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
                'blocks': [{'type': 'text', 'text': answer_text}],
                'tool_calls': list(tool_calls.values()),
            }
            for completed_message_id, completed_content in message_texts.items():
                if not completed_content:
                    continue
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
                    usage=final_usage,
                )
            yield encode('turn.completed', {'status': 'completed', 'finish_reason': 'stop'})
        except asyncio.CancelledError:
            raise
        except Exception as exc:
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
