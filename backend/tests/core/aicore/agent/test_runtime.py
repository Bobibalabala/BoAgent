"""AICore AgentRuntime 适配测试。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from typing import Any

import pytest
from langchain_core.messages import AIMessage as LangChainAIMessage
from langchain_core.messages import AIMessageChunk as LangChainAIMessageChunk
from langchain_core.messages import HumanMessage as LangChainHumanMessage

from boagent.core.aicore.agent.runtime import FrameworkAgentRuntime
from boagent.core.aicore.agent.runtime import as_runtime
from boagent.core.aicore.message import HumanMessage


class FakeGraph:
    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            'messages': [
                LangChainHumanMessage(content='hello'),
                LangChainAIMessage(content='world'),
            ],
        }

    def stream_events(
        self,
        payload: dict[str, Any],
        *,
        version: str,
    ) -> Iterator[dict[str, Any]]:
        yield {
            'event': 'on_chat_model_start',
            'run_id': 'model-run-1',
            'data': {},
        }
        yield {
            'event': 'on_chat_model_stream',
            'run_id': 'model-run-1',
            'data': {'chunk': LangChainAIMessageChunk(content='world')},
        }
        yield {
            'event': 'on_tool_start',
            'run_id': '00000000-0000-0000-0000-000000000001',
            'name': 'ls',
            'metadata': {'tool_call_id': 'call-ls'},
            'data': {'input': {}},
        }
        yield {
            'event': 'on_tool_start',
            'run_id': '00000000-0000-0000-0000-000000000002',
            'name': 'write_file',
            'metadata': {'tool_call_id': 'call-write'},
            'data': {'input': {}},
        }
        yield {
            'event': 'on_tool_end',
            'run_id': '00000000-0000-0000-0000-000000000001',
            'name': 'ls',
            'data': {'output': 'listed'},
        }
        yield {
            'event': 'on_tool_end',
            'run_id': '00000000-0000-0000-0000-000000000002',
            'name': 'write_file',
            'data': {'output': 'written'},
        }

    def stream(self, payload: dict[str, Any]) -> Iterator[dict[str, Any]]:
        return self.stream_events(payload, version='v2')

    async def ainvoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.invoke(payload)

    async def astream_events(
        self,
        payload: dict[str, Any],
        *,
        version: str,
    ) -> AsyncIterator[dict[str, Any]]:
        for event in self.stream_events(payload, version=version):
            yield event


@pytest.mark.asyncio
async def test_framework_runtime_invokes_with_platform_messages() -> None:
    runtime = FrameworkAgentRuntime(FakeGraph())

    result = await runtime.ainvoke([HumanMessage(content='hello')])

    assert result.message is not None
    assert result.message.content == 'world'
    assert [message.content for message in result.messages] == ['hello', 'world']


@pytest.mark.asyncio
async def test_framework_runtime_streams_normalized_message_events() -> None:
    runtime = as_runtime(FakeGraph())

    events = [event async for event in runtime.astream([HumanMessage(content='hello')])]

    assert [event.kind for event in events] == [
        'message.started',
        'message.delta',
        'tool.call.started',
        'tool.call.started',
        'tool.message',
        'tool.message',
    ]
    assert events[0].data['message_id'] == 'model-run-1'
    assert events[1].data['message_id'] == 'model-run-1'
    assert events[2].data['tool_call_id'] == 'call-ls'
    assert events[3].data['tool_call_id'] == 'call-write'
    assert events[4].data['tool_call_id'] == 'call-ls'
    assert events[5].data['tool_call_id'] == 'call-write'


@pytest.mark.asyncio
async def test_framework_runtime_correlates_concurrent_same_name_tool_runs() -> None:
    class SameNameGraph(FakeGraph):
        def stream_events(
            self,
            payload: dict[str, Any],
            *,
            version: str,
        ) -> Iterator[dict[str, Any]]:
            yield {
                'event': 'on_tool_start',
                'run_id': '00000000-0000-0000-0000-000000000011',
                'name': 'search',
                'metadata': {'tool_call_id': 'call-search-1'},
                'data': {'input': {'query': 'first'}},
            }
            yield {
                'event': 'on_tool_start',
                'run_id': '00000000-0000-0000-0000-000000000012',
                'name': 'search',
                'metadata': {'tool_call_id': 'call-search-2'},
                'data': {'input': {'query': 'second'}},
            }
            yield {
                'event': 'on_tool_end',
                'run_id': '00000000-0000-0000-0000-000000000012',
                'name': 'search',
                'data': {'output': 'second'},
            }
            yield {
                'event': 'on_tool_end',
                'run_id': '00000000-0000-0000-0000-000000000011',
                'name': 'search',
                'data': {'output': 'first'},
            }

    runtime = FrameworkAgentRuntime(SameNameGraph())
    events = list(runtime.stream([HumanMessage(content='hello')]))

    assert [event.data.get('tool_call_id') for event in events] == [
        'call-search-1',
        'call-search-2',
        'call-search-2',
        'call-search-1',
    ]


def test_framework_runtime_invokes_synchronously() -> None:
    runtime = FrameworkAgentRuntime(FakeGraph())

    result = runtime.invoke([HumanMessage(content='hello')])

    assert result.message is not None
    assert result.message.content == 'world'


def test_framework_runtime_streams_synchronously() -> None:
    runtime = FrameworkAgentRuntime(FakeGraph())

    events = list(runtime.stream([HumanMessage(content='hello')]))

    assert [event.kind for event in events] == [
        'message.started',
        'message.delta',
        'tool.call.started',
        'tool.call.started',
        'tool.message',
        'tool.message',
    ]
    assert events[0].data['message_id'] == 'model-run-1'
    assert events[1].data['message_id'] == 'model-run-1'
    assert events[1].data['content_delta'] == 'world'
