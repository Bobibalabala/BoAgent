"""将框架 Agent 适配为统一 AgentRuntime。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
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
        """同步消费底层 Agent 事件并转换为标准事件。"""
        stream = getattr(self._agent, 'stream_events', None)
        if stream is None:
            stream = self._agent.stream
            raw_events = stream(self._input(messages, context))
        else:
            raw_events = stream(
                self._input(messages, context),
                version='v2',
            )
        for raw_event in raw_events:
            event = self._event(raw_event)
            if event is not None:
                yield event

    async def ainvoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult:
        """调用底层 Agent 并转换最终消息。"""
        result = await self._agent.ainvoke(
            self._input(messages, context),
        )
        return self._result(result)

    async def _astream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[RuntimeEvent]:
        """消费底层 Agent 流并转换为标准事件。"""
        async for raw_event in self._agent.astream_events(
            self._input(messages, context),
            version='v2',
        ):
            event = self._event(raw_event)
            if event is not None:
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
    def _event(raw: Any) -> RuntimeEvent | None:
        if not isinstance(raw, Mapping):
            return None
        event_name = raw.get('event')
        data = raw.get('data')
        if event_name == 'on_chat_model_stream' and isinstance(data, Mapping):
            chunk = data.get('chunk')
            if chunk is not None:
                normalized = from_langchain_chunk(chunk)
                return RuntimeEvent(
                    kind='message.delta',
                    data={
                        'content_delta': normalized.content_delta,
                        'reasoning_delta': normalized.reasoning_delta,
                        'tool_call_deltas': normalized.tool_call_deltas,
                        'usage': normalized.usage,
                        'finish_reason': normalized.finish_reason,
                    },
                )
        if event_name == 'on_tool_end' and isinstance(data, Mapping):
            output = data.get('output')
            message = from_langchain_message(output) if hasattr(output, 'content') else None
            return RuntimeEvent(
                kind='tool.message',
                data={'message': message},
            )
        if event_name == 'on_tool_start' and isinstance(data, Mapping):
            return RuntimeEvent(
                kind='tool.call.started',
                data={
                    'name': data.get('name'),
                    'input': data.get('input'),
                },
            )
        if event_name == 'on_chain_end':
            return RuntimeEvent(kind='run.completed')
        return None


def as_runtime(agent: Any) -> AgentRuntime:
    """将底层框架 Agent 包装为 AgentRuntime。"""
    if (
        callable(getattr(agent, 'invoke', None))
        and callable(getattr(agent, 'stream_events', None))
    ) or (
        callable(getattr(agent, 'ainvoke', None))
        and callable(getattr(agent, 'astream_events', None))
    ):
        return FrameworkAgentRuntime(agent)
    return agent
