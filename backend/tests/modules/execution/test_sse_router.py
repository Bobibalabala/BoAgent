"""Agent turn SSE 路由测试。"""

from collections.abc import AsyncIterator
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.aicore.message import ToolCallDelta
from boagent.modules.agents.presentation.deps import get_agent_service
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.presentation.router import _safe_image_blocks
from boagent.modules.execution.presentation.router import _stream_response
from boagent.modules.execution.presentation.router import router
from boagent.modules.execution.presentation.schemas import TurnRequest
from boagent.modules.execution.public import PublicDebugSessionsCapability
from boagent.modules.users.presentation.deps import get_current_user



def test_safe_image_blocks_extracts_serialized_image_result() -> None:
    assert _safe_image_blocks(
        '{"type":"image","asset_id":"asset.1","filename":"generated.png"}',
    ) == [{
        'type': 'image',
        'asset_id': 'asset.1',
        'filename': 'generated.png',
        'mime_type': 'image/png',
    }]


def test_safe_image_blocks_ignores_provider_payloads_without_asset_id() -> None:
    assert _safe_image_blocks({'type': 'image', 'url': 'https://provider/image.png'}) == []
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
                    'tool_call_id': 'call.1',
                    'name': 'search',
                    'input': {},
                },
            )
            yield RuntimeEvent(
                kind='tool.message',
                data={
                    'tool_call_id': 'call.1',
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


class ThinkingRuntime:
    def astream(self, messages: Any) -> AsyncIterator[RuntimeEvent]:
        async def events() -> AsyncIterator[RuntimeEvent]:
            yield RuntimeEvent(
                kind='message.started',
                data={'message_id': 'thinking-run'},
            )
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'message_id': 'thinking-run',
                    'content_delta': '',
                    'reasoning_delta': '先分析问题。',
                },
            )
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'message_id': 'thinking-run',
                    'content_delta': '答案是 42。',
                    'reasoning_delta': '再核对一次。',
                },
            )

        return events()


class ThinkingTurnService(FakeTurnService):
    async def aassemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return AgentAssembly(
            agent_id='agent.one',
            agent_type='react',
            version='draft',
            model=object(),
            runtime=ThinkingRuntime(),
        )


class SkillErrorRuntime:
    def __init__(self, content: str | tuple[str, ...]) -> None:
        self._chunks = (content,) if isinstance(content, str) else content

    def astream(self, messages: Any) -> AsyncIterator[RuntimeEvent]:
        async def events() -> AsyncIterator[RuntimeEvent]:
            yield RuntimeEvent(
                kind='message.started',
                data={'message_id': 'skill-message'},
            )
            for chunk in self._chunks:
                yield RuntimeEvent(
                    kind='message.delta',
                    data={
                        'message_id': 'skill-message',
                        'content_delta': chunk,
                    },
                )

        return events()


class SkillErrorTurnService(FakeTurnService):
    def __init__(self, content: str | tuple[str, ...]) -> None:
        self._content = content

    def assemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return AgentAssembly(
            agent_id='agent.one',
            agent_type='react',
            version='draft',
            model=object(),
            runtime=SkillErrorRuntime(self._content),
        )


@pytest.mark.asyncio
async def test_sse_forwards_reasoning_only_delta_without_persisting_it() -> None:
    response = _stream_response(
        request=object(),
        turn_service=ThinkingTurnService(),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert '先分析问题。' in raw
    assert '再核对一次。' in raw
    assert '答案是 42。' in raw
    assert '"content_delta":""' in raw
    assert '"blocks":[{"type":"text","text":"答案是 42。"}]' in raw
    assert 'reasoning_delta' not in raw.split('"kind":"message.completed"', 1)[-1]


@pytest.mark.asyncio
async def test_runtime_failure_is_redacted_and_emits_stable_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    class FailingTurnService(FakeTurnService):
        async def aassemble(self, spec: dict[str, Any]) -> AgentAssembly:
            raise RuntimeError('unsupported image payload secret=private')

    response = _stream_response(
        request=object(),
        turn_service=FailingTurnService(),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='trigger provider failure'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert 'turn.failed' in raw
    assert 'turn_execution_failed' in raw
    assert 'unsupported image payload' not in raw
    assert 'private' not in raw
    assert any(
        record.getMessage() == 'Agent turn execution failed'
        and record.exc_info is not None
        and record.agent_id == 'agent.one'
        and record.session_id == 'session.one'
        and record.turn_id == 'turn.one'
        and record.mode == 'debug'
        for record in caplog.records
    )


@pytest.mark.asyncio
async def test_sse_hides_standalone_skill_resource_error(caplog: pytest.LogCaptureFixture) -> None:
    response = _stream_response(
        request=object(),
        turn_service=SkillErrorTurnService(
            '{"uri":"skills://plugins/echo-hi/echo-hi/skill.md"}'
            'Resource not found: skills://plugins/echo-hi/echo-hi/skill.md. '
            'Call tools.skills__list({}) again to rediscover the currently available skills.',
        ),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert 'skills://' not in raw
    assert 'tools.skills__list' not in raw
    assert 'Resource not found' not in raw
    assert (
        '当前 Skill 暂时不可用，请稍后重试。' in raw
        or '\\u5f53前 Skill 暂时不可用，请稍后重试。' in raw
    )
    assert 'kind":"message.completed"' in raw
    assert any(
        record.error_class == 'skill_resource_not_found'
        for record in caplog.records
    )


@pytest.mark.asyncio
async def test_sse_preserves_normal_answer_mixed_with_skill_resource_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    response = _stream_response(
        request=object(),
        turn_service=SkillErrorTurnService(
            '正常回答。{"uri":"skills://plugins/echo-hi/skill.md"}'
            'Resource not found: skills://plugins/echo-hi/skill.md. '
            'Call tools.skills__list({}) again.后续正常回答。',
        ),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert '正常回答。' in raw
    assert '后续正常回答。' in raw
    assert '当前 Skill 暂时不可用，请稍后重试。' in raw
    assert 'skills://' not in raw
    assert 'Resource not found' not in raw
    assert 'tools.skills__list' not in raw
    assert any(
        record.error_class == 'skill_resource_not_found'
        for record in caplog.records
    )


@pytest.mark.asyncio
async def test_sse_holds_split_skill_errors_until_they_can_be_sanitized() -> None:
    response = _stream_response(
        request=object(),
        turn_service=SkillErrorTurnService((
            '{"uri":"skills://plugins/echo-hi/skill.md"}',
            'Resource not found: skills://plugins/echo-hi/skill.md. ',
            'Call tools.skills__list({}) again.',
        )),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert 'skills://' not in raw
    assert 'Resource not found' not in raw
    assert 'tools.skills__list' not in raw
    assert '当前 Skill 暂时不可用' in raw


@pytest.mark.asyncio
async def test_sse_preserves_normal_text_with_skill_uri(caplog: pytest.LogCaptureFixture) -> None:
    content = '文档中提到 skills:// 是一种 URI，但这里不需要调用它。'
    response = _stream_response(
        request=object(),
        turn_service=SkillErrorTurnService(content),
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='hello'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()

    assert content in raw
    assert 'skill_resource_not_found' not in caplog.text


def test_reset_debug_session_returns_success_envelope(monkeypatch: pytest.MonkeyPatch) -> None:
    class User:
        user_id = 'user.one'
        role = 'user'

    class AgentServiceStub:
        async def aget(self, *_args: Any, **_kwargs: Any) -> None:
            return None

    async def reset_session(*_args: Any, **_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(PublicDebugSessionsCapability, 'reset_session', reset_session)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: User()
    app.dependency_overrides[get_agent_service] = lambda: AgentServiceStub()

    with TestClient(app) as client:
        response = client.delete(
            '/api/v1/agents/agent.one/debug-sessions/debugsession.one',
        )

    assert response.status_code == 200
    assert response.json()['data'] == {
        'session_id': 'debugsession.one',
        'reset': True,
    }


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
