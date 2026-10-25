"""Agent turn SSE 路由测试。"""

from collections.abc import AsyncIterator
from typing import Any

import pytest

from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.aicore.message import ToolCallDelta
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.presentation.router import _stream_response
from boagent.modules.execution.presentation.schemas import TurnRequest


class FakeRuntime:
    def astream(self, messages: Any) -> AsyncIterator[RuntimeEvent]:
        async def events() -> AsyncIterator[RuntimeEvent]:
            yield RuntimeEvent(
                kind='message.started',
                data={'message_id': 'model-run-1'},
            )
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'message_id': 'model-run-1',
                    'content_delta': '',
                    'tool_call_deltas': (
                        ToolCallDelta(
                            name='search',
                            arguments_delta='{}',
                            call_id='call.1',
                            index=0,
                        ),
                    ),
                    'usage': {
                        'input_tokens': 2,
                        'output_tokens': 1,
                        'total_tokens': 3,
                    },
                },
            )
            yield RuntimeEvent(
                kind='tool.call.started',
                data={
                    'name': 'search',
                    'input': {},
                },
            )
            yield RuntimeEvent(
                kind='tool.message',
                data={
                    'name': 'search',
                    'content': 'found',
                    'status': 'completed',
                },
            )
            yield RuntimeEvent(
                kind='message.started',
                data={'message_id': 'model-run-2'},
            )
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'message_id': 'model-run-2',
                    'content_delta': 'The answer is 42.',
                },
            )

        return events()


class FakeTurnService:
    def create_context(self, **kwargs: Any) -> tuple[Any, dict[str, Any], tuple[Any, ...], Any]:
        return (
            TurnContext(
                session_id='session.one',
                turn_id='turn.one',
                agent_id='agent.one',
                message='hello',
                mode='stream',
                version='published',
            ),
            {
                'agent_info': {
                    'agent_id': 'agent.one',
                    'agent_type': 'react',
                    'version': 'published',
                },
            },
            (),
            None,
        )

    def assemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return AgentAssembly(
            agent_id='agent.one',
            agent_type='react',
            version='published',
            model=object(),
            runtime=FakeRuntime(),
        )

    async def aassemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return self.assemble(spec)


class IdlessStartRuntime:
    """Real LangChain shape: start events omit `tool_call_id`, results carry it."""

    def astream(self, messages: Any) -> AsyncIterator[RuntimeEvent]:
        async def events() -> AsyncIterator[RuntimeEvent]:
            yield RuntimeEvent(kind='message.started', data={'message_id': 'model-run-1'})
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'message_id': 'model-run-1',
                    'content_delta': '',
                    'tool_call_deltas': (
                        ToolCallDelta(
                            name='get_current_time',
                            arguments_delta='{}',
                            call_id=None,
                            index=0,
                        ),
                    ),
                },
            )
            yield RuntimeEvent(
                kind='tool.call.started',
                data={
                    'run_id': 'tool-run-1',
                    'name': 'get_current_time',
                    'input': {},
                    'tool_call_id': None,
                },
            )
            yield RuntimeEvent(
                kind='tool.message',
                data={
                    'run_id': 'tool-run-1',
                    'tool_call_id': 'call_actual',
                    'name': 'get_current_time',
                    'content': '2026-10-25T20:15:00Z',
                    'status': 'completed',
                },
            )

        return events()


class IdlessTurnService(FakeTurnService):
    def assemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return AgentAssembly(
            agent_id='agent.one',
            agent_type='react',
            version='published',
            model=object(),
            runtime=IdlessStartRuntime(),
        )


async def _stream(service: FakeTurnService) -> str:
    response = _stream_response(
        request=object(),
        turn_service=service,
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello', session_id='session.one'),
        mode='stream',
        default_version='published',
    )
    chunks = [chunk async for chunk in response.body_iterator]
    return b''.join(
        chunk if isinstance(chunk, bytes) else chunk.encode()
        for chunk in chunks
    ).decode()


@pytest.mark.asyncio
async def test_stream_response_reuses_one_card_when_start_has_no_call_id() -> None:
    content = await _stream(IdlessTurnService())

    assert content.count('"kind":"tool.call.started"') == 1
    assert content.count('"kind":"tool.message"') == 1
    card_key = 'model-run-1:0'
    assert f'"kind":"tool.call.started","data":{{"message_id":"model-run-1","tool_call_id":"{card_key}"' in content
    assert content.count(f'"tool_call_id":"{card_key}"') == 3
    assert '"tool_call_id":"call_actual"' not in content


@pytest.mark.asyncio
async def test_stream_response_emits_identity_ai_usage_and_tool_events() -> None:
    response = _stream_response(
        request=object(),
        turn_service=FakeTurnService(),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello', session_id='session.one'),
        mode='stream',
        default_version='published',
    )

    chunks = [chunk async for chunk in response.body_iterator]
    content = b''.join(
        chunk if isinstance(chunk, bytes) else chunk.encode()
        for chunk in chunks
    ).decode()

    assert 'event: turn.chunk' in content
    assert '"session_id":"session.one"' in content
    assert '"kind":"usage"' in content
    assert '"kind":"tool.call.delta"' in content
    assert '"kind":"tool.call.started"' in content
    assert '"kind":"tool.message"' in content
    assert '"kind":"tool.call.started","data":{"message_id":"model-run-1","tool_call_id":"call.1"' in content
    assert '"kind":"message.completed","data":{"message_id":"model-run-2"' in content
    assert '"kind":"message.completed","data":{"message_id":"model-run-1"' not in content
    assert '"tool_call_id":"call.1"' in content
    assert '"kind":"turn.completed"' in content
