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
) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        turn, spec, messages = turn_service.create_context(
            agent_id=agent_id,
            spec_path=spec_path,
            message=data.message,
            session_id=data.session_id,
            mode=mode,
        )
        seq = 0

        def encode(kind: str, payload: dict[str, Any]) -> str:
            nonlocal seq
            seq += 1
            event_id = f'{turn.run_id}:{seq}'
            return encode_sse(
                event=TurnEventEnvelope(
                    event_id=event_id,
                    run_id=turn.run_id,
                    session_id=turn.session_id,
                    seq=seq,
                    kind=kind,
                    data=payload,
                    timestamp=now_timestamp(),
                ),
            )

        try:
            assembly = turn_service.assemble(spec)
            yield encode(
                'run.started',
                {
                    'agent_id': agent_id,
                    'agent_type': assembly.agent_type,
                    'version': data.version or default_version,
                },
            )
            message_id = new_id('msg')
            yield encode('message.started', {'message_id': message_id, 'role': 'assistant'})
            async for runtime_event in assembly.runtime.astream(messages):
                payload = dict(runtime_event.data)
                if runtime_event.kind == 'message.delta':
                    tool_deltas = payload.pop('tool_call_deltas', ())
                    usage = payload.pop('usage', None)
                    yield encode(
                        'message.delta',
                        {'message_id': message_id, 'role': 'assistant', **payload},
                    )
                    for tool_delta in tool_deltas:
                        yield encode(
                            'tool.call.delta',
                            {
                                'message_id': message_id,
                                'tool_call_id': tool_delta.call_id,
                                'index': tool_delta.index,
                                'name': tool_delta.name,
                                'arguments_delta': tool_delta.arguments_delta,
                            },
                        )
                    if usage:
                        yield encode('usage', _usage_data(usage, final=False))
                elif runtime_event.kind == 'run.completed':
                    continue
                elif runtime_event.kind == 'tool.message':
                    yield encode('tool.message', _tool_message(payload))
                else:
                    yield encode(runtime_event.kind, payload)
            yield encode('message.completed', {
                'message_id': message_id,
                'role': 'assistant',
                'content': '',
                'tool_calls': [],
                'finish_reason': 'stop',
            })
            yield encode('run.completed', {'status': 'completed', 'finish_reason': 'stop'})
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception(
                'Agent turn failed',
                extra={'agent_id': agent_id, 'session_id': turn.session_id},
            )
            yield encode(
                'run.failed',
                {
                    'status': 'failed',
                    'error_code': 'turn_execution_failed',
                    'message': 'Agent execution failed',
                    'retryable': False,
                },
            )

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
