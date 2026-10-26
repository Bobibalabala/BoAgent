"""用真实 LangChain Agent 验证一次工具调用只产生一张卡片。"""

from collections.abc import AsyncIterator
from typing import Any

import pytest

from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.messages import AIMessageChunk
from langchain_core.messages import ToolMessage
from langchain_core.outputs import ChatGeneration
from langchain_core.outputs import ChatGenerationChunk
from langchain_core.outputs import ChatResult
from langchain_core.tools import tool

from boagent.core.aicore.agent.runtime import as_runtime
from boagent.modules.execution.domain.runtime import AgentAssembly
from boagent.modules.execution.domain.runtime import TurnContext
from boagent.modules.execution.presentation.router import _stream_response
from boagent.modules.execution.presentation.schemas import TurnRequest


@tool
def get_current_time() -> str:
    """返回当前时间。"""
    return '2026-10-25T20:15:00Z'


class StreamingToolModel(BaseChatModel):
    """按真实 provider 的方式分块流出工具调用：id 只出现在首个分块。"""

    step: int = 0

    @property
    def _llm_type(self) -> str:
        return 'boagent-test'

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        return self

    def _generate(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content='现在是 20:15'))])

    def _stream(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any):
        self.step += 1
        if self.step > 1:
            yield ChatGenerationChunk(message=AIMessageChunk(content='现在是 20:15'))
            return
        yield ChatGenerationChunk(message=AIMessageChunk(content=''))
        yield ChatGenerationChunk(message=AIMessageChunk(
            content='',
            tool_call_chunks=[{
                'name': 'get_current_time',
                'args': '',
                'id': 'call_actual',
                'index': 0,
            }],
            tool_calls=[{'name': 'get_current_time', 'args': {}, 'id': 'call_actual'}],
        ))
        yield ChatGenerationChunk(message=AIMessageChunk(
            content='',
            tool_call_chunks=[{
                'name': None,
                'args': '{}',
                'id': None,
                'index': 0,
            }],
            tool_calls=[{'name': 'get_current_time', 'args': {}, 'id': 'call_actual'}],
        ))

    async def _astream(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any):
        for chunk in self._stream(messages, stop, run_manager, **kwargs):
            yield chunk


def _build_assembly() -> AgentAssembly:
    agent = create_agent(model=StreamingToolModel(), tools=[get_current_time])
    return AgentAssembly(
        agent_id='agent.one',
        agent_type='react',
        version='draft',
        model=object(),
        runtime=as_runtime(agent),
    )


class RealAgentTurnService:
    def create_context(self, **kwargs: Any) -> tuple[Any, dict[str, Any], tuple[Any, ...], Any]:
        return (
            TurnContext(
                session_id='session.one',
                turn_id='turn.one',
                agent_id='agent.one',
                message='现在几点',
                mode='debug',
                version='draft',
            ),
            {'agent_info': {'agent_id': 'agent.one', 'agent_type': 'react', 'version': 'draft'}},
            (),
            None,
        )

    def assemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return _build_assembly()

    async def aassemble(self, spec: dict[str, Any]) -> AgentAssembly:
        return self.assemble(spec)


async def _collect(service: Any) -> list[dict[str, Any]]:
    import json

    response = _stream_response(
        request=object(),
        turn_service=service,
        agent_id='agent.one',
        spec_path='ignored',
        data=TurnRequest(message='现在几点'),
        mode='debug',
        default_version='draft',
    )
    raw = b''.join([
        chunk if isinstance(chunk, bytes) else chunk.encode()
        async for chunk in response.body_iterator
    ]).decode()
    events: list[dict[str, Any]] = []
    for block in raw.split('\n\n'):
        data_lines = [part[5:].strip() for part in block.split('\n') if part.startswith('data:')]
        if data_lines:
            events.append(json.loads('\n'.join(data_lines)))
    return events


@pytest.mark.asyncio
async def test_real_agent_keeps_one_tool_card_for_one_call() -> None:
    events = await _collect(RealAgentTurnService())

    delta_ids = {
        event['data'].get('tool_call_id')
        for event in events
        if event['kind'] == 'tool.call.delta'
    }
    started_ids = {
        event['data'].get('tool_call_id')
        for event in events
        if event['kind'] == 'tool.call.started'
    }
    result_ids = {
        event['data'].get('tool_call_id')
        for event in events
        if event['kind'] == 'tool.message'
    }

    assert len(delta_ids) == 1, events
    assert started_ids == delta_ids, events
    assert result_ids == delta_ids, events
    assert len(started_ids) == 1
