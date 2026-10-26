"""将 LangGraph Agent 适配为统一 AgentRuntime。"""

import inspect
from collections.abc import AsyncIterator
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import replace
from inspect import Parameter
from typing import Any

from boagent.core.aicore.agent.protocol import AgentResult
from boagent.core.aicore.agent.protocol import AgentRuntime
from boagent.core.aicore.agent.protocol import RuntimeEvent
from boagent.core.aicore.message import from_langchain_chunk
from boagent.core.aicore.message import from_langchain_message
from boagent.core.aicore.message import to_langchain_message
from boagent.core.aicore.message.types import Message


class FrameworkAgentRuntime:
    """封装 LangChain 兼容的 Agent 图并提供统一执行协议。"""

    def __init__(self, agent: Any) -> None:
        self._agent = agent

    def invoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult:
        """同步调用底层 Agent 并转换最终消息。"""
        result = self._agent.invoke(self._input(messages, context))
        return self._result(result)

    def stream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> Iterator[RuntimeEvent]:
        """同步消费底层 Agent 流并转换标准事件。"""
        stream = getattr(self._agent, 'stream', None)
        if callable(stream) and _supports_parameter(stream, 'stream_mode'):
            yield from self._native_sync_events(stream, messages, context)
            return
        stream_events = getattr(self._agent, 'stream_events', None)
        if callable(stream_events):
            for raw_event in stream_events(
                self._input(messages, context),
                version='v2',
            ):
                event = self._event(raw_event)
                if event is not None:
                    yield event
            return
        if callable(stream):
            yield from self._native_sync_events(stream, messages, context)

    async def ainvoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult:
        """调用底层 Agent 并转换最终消息。"""
        result = await self._agent.ainvoke(self._input(messages, context))
        return self._result(result)

    async def _astream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[RuntimeEvent]:
        """消费底层 Agent 流并转换标准事件。"""
        astream = getattr(self._agent, 'astream', None)
        if callable(astream) and _supports_parameter(astream, 'stream_mode'):
            async for event in self._native_async_events(astream, messages, context):
                yield event
            return
        astream_events = getattr(self._agent, 'astream_events', None)
        if callable(astream_events):
            async for raw_event in astream_events(
                self._input(messages, context),
                version='v2',
            ):
                event = self._event(raw_event)
                if event is not None:
                    yield event
            return
        if callable(astream):
            async for event in self._native_async_events(astream, messages, context):
                yield event

    def astream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[RuntimeEvent]:
        """返回底层 Agent 的标准异步事件流。"""
        return self._astream(messages, context=context)

    @staticmethod
    def _input(
        messages: Sequence[Message],
        context: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {
            'messages': [to_langchain_message(message) for message in messages],
        }
        if context:
            result['context'] = dict(context)
        return result

    @staticmethod
    def _result(raw: Any) -> AgentResult:
        if not isinstance(raw, Mapping):
            return AgentResult()
        raw_messages = raw.get('messages', ())
        messages = tuple(
            from_langchain_message(message)
            for message in raw_messages
            if hasattr(message, 'content')
        )
        return AgentResult(
            message=messages[-1] if messages else None,
            messages=messages,
        )

    @staticmethod
    def _supports_parameter(function: Any, parameter: str) -> bool:
        try:
            signature = inspect.signature(function)
        except (TypeError, ValueError):
            return False
        return parameter in signature.parameters or any(
            item.kind is Parameter.VAR_KEYWORD
            for item in signature.parameters.values()
        )

    def _native_parts(
        self,
        stream: Any,
        messages: Sequence[Message],
        context: Mapping[str, Any] | None,
    ) -> Iterator[RuntimeEvent]:
        kwargs: dict[str, Any] = {'stream_mode': ('messages', 'tools')}
        if self._supports_parameter(stream, 'version'):
            kwargs['version'] = 'v2'
        seen_messages: set[str] = set()
        call_ids_by_index: dict[tuple[str, int], str] = {}
        for part in stream(self._input(messages, context), **kwargs):
            yield from self._native_part(part, seen_messages, call_ids_by_index)

    def _native_sync_events(
        self,
        stream: Any,
        messages: Sequence[Message],
        context: Mapping[str, Any] | None,
    ) -> Iterator[RuntimeEvent]:
        yield from self._native_parts(stream, messages, context)

    async def _native_async_events(
        self,
        stream: Any,
        messages: Sequence[Message],
        context: Mapping[str, Any] | None,
    ) -> AsyncIterator[RuntimeEvent]:
        kwargs: dict[str, Any] = {'stream_mode': ('messages', 'tools')}
        if self._supports_parameter(stream, 'version'):
            kwargs['version'] = 'v2'
        seen_messages: set[str] = set()
        call_ids_by_index: dict[tuple[str, int], str] = {}
        async for part in stream(self._input(messages, context), **kwargs):
            for event in self._native_part(part, seen_messages, call_ids_by_index):
                yield event

    def _native_part(
        self,
        part: Any,
        seen_messages: set[str],
        call_ids_by_index: dict[tuple[str, int], str],
    ) -> Iterator[RuntimeEvent]:
        if not isinstance(part, Mapping):
            return
        stream_type = part.get('type')
        data = part.get('data')
        if stream_type == 'tools' and isinstance(data, Mapping):
            event = self._tool_part(data)
            if event is not None:
                yield event
            return
        if stream_type == 'messages' and isinstance(data, tuple) and len(data) == 2:
            chunk, metadata = data
            if not isinstance(metadata, Mapping) or metadata.get('ls_integration') not in {'langchain_chat_model', None}:
                return
            message_id = metadata.get('run_id')
            if not isinstance(message_id, str):
                message_id = getattr(chunk, 'id', None)
            if not isinstance(message_id, str) or not message_id:
                return
            if message_id not in seen_messages:
                seen_messages.add(message_id)
                yield RuntimeEvent(kind='message.started', data={'message_id': message_id})
            if not hasattr(chunk, 'content') or not hasattr(chunk, 'tool_call_chunks'):
                return
            normalized = from_langchain_chunk(chunk)
            deltas = tuple(
                self._identified_delta(message_id, delta, call_ids_by_index)
                for delta in normalized.tool_call_deltas
            )
            if not normalized.content_delta and not normalized.reasoning_delta and not deltas and not normalized.usage:
                return
            yield RuntimeEvent(
                kind='message.delta',
                data={
                    'content_delta': normalized.content_delta,
                    'reasoning_delta': normalized.reasoning_delta,
                    'tool_call_deltas': deltas,
                    'usage': normalized.usage,
                    'finish_reason': normalized.finish_reason,
                    'message_id': message_id,
                },
            )

    @staticmethod
    def _identified_delta(
        message_id: str,
        delta: Any,
        call_ids_by_index: dict[tuple[str, int], str],
    ) -> Any:
        index = delta.index
        if index is None:
            return delta
        key = (message_id, index)
        if delta.call_id:
            call_ids_by_index[key] = delta.call_id
            return delta
        call_id = call_ids_by_index.get(key)
        return replace(delta, call_id=call_id) if call_id else delta

    @staticmethod
    def _tool_part(data: Mapping[str, Any]) -> RuntimeEvent | None:
        event_name = data.get('event')
        call_id = data.get('tool_call_id')
        if not isinstance(call_id, str) or not call_id:
            return None
        if event_name == 'tool-started':
            return RuntimeEvent(
                kind='tool.call.started',
                data={
                    'tool_call_id': call_id,
                    'name': data.get('tool_name'),
                    'input': data.get('input'),
                },
            )
        if event_name in {'tool-finished', 'tool-error'}:
            output = data.get('output')
            if event_name == 'tool-error':
                content = data.get('message', 'Tool execution failed')
                status = 'failed'
                name = data.get('tool_name')
            else:
                content = getattr(output, 'content', output)
                status = 'failed' if getattr(output, 'status', None) == 'error' else 'completed'
                name = getattr(output, 'name', None)
            return RuntimeEvent(
                kind='tool.message',
                data={
                    'tool_call_id': call_id,
                    'name': name,
                    'content': content,
                    'status': status,
                },
            )
        return None

    @staticmethod
    def _event(raw: Any) -> RuntimeEvent | None:
        """Normalize astream_events fallback without substituting run IDs."""
        if not isinstance(raw, Mapping):
            return None
        event_name = raw.get('event')
        data = raw.get('data')
        run_id = raw.get('run_id')
        if not isinstance(run_id, str):
            return None
        if event_name == 'on_chat_model_start':
            return RuntimeEvent(kind='message.started', data={'message_id': run_id})
        if event_name == 'on_chat_model_stream' and isinstance(data, Mapping):
            chunk = data.get('chunk')
            if chunk is None:
                return None
            normalized = from_langchain_chunk(chunk)
            return RuntimeEvent(
                kind='message.delta',
                data={
                    'content_delta': normalized.content_delta,
                    'reasoning_delta': normalized.reasoning_delta,
                    'tool_call_deltas': normalized.tool_call_deltas,
                    'usage': normalized.usage,
                    'finish_reason': normalized.finish_reason,
                    'message_id': run_id,
                },
            )
        if event_name == 'on_tool_start' and isinstance(data, Mapping):
            metadata = raw.get('metadata')
            call_id = metadata.get('tool_call_id') if isinstance(metadata, Mapping) else None
            if not isinstance(call_id, str) or not call_id:
                return None
            return RuntimeEvent(
                kind='tool.call.started',
                data={
                    'name': raw.get('name'),
                    'input': data.get('input'),
                    'tool_call_id': call_id,
                },
            )
        if event_name == 'on_tool_end' and isinstance(data, Mapping):
            output = data.get('output')
            message = from_langchain_message(output) if hasattr(output, 'content') else None
            call_id = getattr(message, 'tool_call_id', None) or data.get('tool_call_id')
            if not isinstance(call_id, str) or not call_id:
                return None
            return RuntimeEvent(
                kind='tool.message',
                data={
                    'message': message,
                    'tool_call_id': call_id,
                    'name': getattr(message, 'name', None) or raw.get('name'),
                    'status': 'completed',
                },
            )
        if event_name == 'on_tool_error' and isinstance(data, Mapping):
            call_id = data.get('tool_call_id')
            if not isinstance(call_id, str) or not call_id:
                return None
            return RuntimeEvent(
                kind='tool.message',
                data={
                    'tool_call_id': call_id,
                    'name': raw.get('name'),
                    'content': 'Tool execution failed',
                    'status': 'failed',
                },
            )
        if event_name == 'on_chain_end':
            return RuntimeEvent(kind='run.completed')
        return None


def _supports_parameter(function: Any, parameter: str) -> bool:
    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        return False
    return parameter in signature.parameters or any(
        item.kind is inspect.Parameter.VAR_KEYWORD
        for item in signature.parameters.values()
    )


def as_runtime(agent: Any) -> AgentRuntime:
    """将底层框架 Agent 包装为 AgentRuntime。"""
    if (
        callable(getattr(agent, 'invoke', None))
        and callable(getattr(agent, 'stream_events', None))
    ) or (
        callable(getattr(agent, 'ainvoke', None))
        and (
            callable(getattr(agent, 'astream_events', None))
            or callable(getattr(agent, 'astream', None))
        )
    ):
        return FrameworkAgentRuntime(agent)
    return agent
