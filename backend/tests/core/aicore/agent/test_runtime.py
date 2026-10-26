"""统一的 AgentRuntime 事件流回归测试。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from typing import Any

import pytest

from langchain_core.messages import AIMessage as LangChainAIMessage
from langchain_core.messages import AIMessageChunk as LangChainAIMessageChunk
from langchain_core.messages import HumanMessage as LangChainHumanMessage
from langchain_core.messages import ToolMessage as LangChainToolMessage

from boagent.core.aicore.agent.runtime import FrameworkAgentRuntime
from boagent.core.aicore.agent.runtime import as_runtime
from boagent.core.aicore.message import HumanMessage


def _tool_message_chunk(
    *,
    name: str | None,
    arguments: str,
    call_id: str | None,
    index: int,
) -> LangChainAIMessageChunk:
    return LangChainAIMessageChunk(
        content='',
        tool_call_chunks=[{
            'name': name,
            'args': arguments,
            'id': call_id,
            'index': index,
        }],
    )


def _native_message_part(
    *,
    run_id: str,
    chunk: LangChainAIMessageChunk,
    node: str = 'model',
) -> dict[str, Any]:
    return {
        'type': 'messages',
        'data': (
            chunk,
            {
                'run_id': run_id,
                'langgraph_node': node,
                'ls_integration': 'langchain_chat_model',
            },
        ),
    }


def _native_tool_part(
    event: str,
    *,
    tool_call_id: str | None,
    name: str = 'search',
    output: Any = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {'event': event, 'tool_name': name}
    if tool_call_id is not None:
        data['tool_call_id'] = tool_call_id
    if event == 'tool-started':
        data['input'] = {'query': name}
    else:
        data['output'] = output
    return {'type': 'tools', 'data': data}


class FakeGraph:
    def __init__(self) -> None:
        self.native_parts = [
            _native_message_part(
                run_id='model-run-1',
                chunk=LangChainAIMessageChunk(content='ordinary text'),
            ),
            _native_message_part(
                run_id='model-run-1',
                chunk=_tool_message_chunk(
                    name='lookup',
                    arguments='',
                    call_id='call-1',
                    index=0,
                ),
            ),
            _native_message_part(
                run_id='model-run-1',
                chunk=_tool_message_chunk(
                    name=None,
                    arguments='{}',
                    call_id=None,
                    index=0,
                ),
            ),
            {
                'type': 'tools',
                'data': {
                    'event': 'tool-started',
                    'tool_call_id': 'call-1',
                    'tool_name': 'lookup',
                    'input': {},
                },
            },
            {
                'type': 'tools',
                'data': {
                    'event': 'tool-finished',
                    'tool_call_id': 'call-1',
                    'tool_name': 'lookup',
                    'output': LangChainToolMessage(
                        content='result',
                        tool_call_id='call-1',
                        name='lookup',
                    ),
                },
            },
        ]
        self.sync_stream_mode: tuple[str, ...] | None = None
        self.async_stream_mode: tuple[str, ...] | None = None

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            'messages': [
                LangChainHumanMessage(content='hello'),
                LangChainAIMessage(content='world'),
            ],
        }

    async def ainvoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.invoke(payload)

    def stream(
        self,
        payload: dict[str, Any],
        *,
        stream_mode: tuple[str, ...],
        version: str,
    ) -> Iterator[dict[str, Any]]:
        self.sync_stream_mode = stream_mode
        yield from self.native_parts

    async def astream(
        self,
        payload: dict[str, Any],
        *,
        stream_mode: tuple[str, ...],
        version: str,
    ) -> AsyncIterator[dict[str, Any]]:
        self.async_stream_mode = stream_mode
        for part in self.native_parts:
            yield part


def test_framework_runtime_invokes_with_platform_messages() -> None:
    runtime = FrameworkAgentRuntime(FakeGraph())

    result = runtime.invoke([HumanMessage(content='hello')])

    assert result.message is not None
    assert result.message.content == 'world'
    assert [message.content for message in result.messages] == ['hello', 'world']


@pytest.mark.asyncio
async def test_native_async_stream_preserves_model_tool_call_id_across_chunks() -> None:
    graph = FakeGraph()
    runtime = as_runtime(graph)

    events = [event async for event in runtime.astream([HumanMessage(content='hello')])]

    assert graph.async_stream_mode == ('messages', 'tools')
    deltas = [delta for event in events if event.kind == 'message.delta' for delta in event.data['tool_call_deltas']]
    assert [delta.call_id for delta in deltas] == ['call-1', 'call-1']
    lifecycle = [
        event.data['tool_call_id']
        for event in events
        if event.kind in {'tool.call.started', 'tool.message'}
    ]
    assert lifecycle == ['call-1', 'call-1']


def test_native_sync_stream_uses_same_tool_call_id() -> None:
    graph = FakeGraph()
    runtime = FrameworkAgentRuntime(graph)

    events = list(runtime.stream([HumanMessage(content='hello')]))

    assert graph.sync_stream_mode == ('messages', 'tools')
    assert [
        event.data['tool_call_id']
        for event in events
        if event.kind in {'tool.call.started', 'tool.message'}
    ] == ['call-1', 'call-1']


@pytest.mark.asyncio
async def test_concurrent_same_name_calls_keep_distinct_native_ids() -> None:
    parts = [
        _native_message_part(
            run_id='model-run',
            chunk=_tool_message_chunk(name='search', arguments='{}', call_id='search-1', index=0),
        ),
        _native_message_part(
            run_id='model-run',
            chunk=_tool_message_chunk(name='search', arguments='{}', call_id='search-2', index=1),
        ),
        _native_tool_part('tool-started', tool_call_id='search-1'),
        _native_tool_part('tool-started', tool_call_id='search-2'),
        _native_tool_part(
            'tool-finished',
            tool_call_id='search-2',
            output=LangChainToolMessage(content='two', tool_call_id='search-2', name='search'),
        ),
        _native_tool_part(
            'tool-finished',
            tool_call_id='search-1',
            output=LangChainToolMessage(content='one', tool_call_id='search-1', name='search'),
        ),
    ]
    graph = FakeGraph()
    graph.native_parts = parts
    events = [event async for event in FrameworkAgentRuntime(graph).astream([HumanMessage(content='hello')])]

    assert [
        (event.kind, event.data['tool_call_id'])
        for event in events
        if event.kind in {'tool.call.started', 'tool.message'}
    ] == [
        ('tool.call.started', 'search-1'),
        ('tool.call.started', 'search-2'),
        ('tool.message', 'search-2'),
        ('tool.message', 'search-1'),
    ]


def test_missing_native_tool_call_id_is_ignored() -> None:
    graph = FakeGraph()
    graph.native_parts = [
        _native_tool_part('tool-started', tool_call_id=None),
        _native_tool_part('tool-finished', tool_call_id=None, output='result'),
    ]

    events = list(FrameworkAgentRuntime(graph).stream([HumanMessage(content='hello')]))

    assert events == []
