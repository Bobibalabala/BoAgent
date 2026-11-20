"""LangChain 消息与 AICore 消息之间的转换。"""

from collections.abc import Mapping
from typing import Any

from langchain_core.messages import AIMessage as LangChainAIMessage
from langchain_core.messages import AIMessageChunk as LangChainAIMessageChunk
from langchain_core.messages import BaseMessage
from langchain_core.messages import ChatMessage as LangChainChatMessage
from langchain_core.messages import HumanMessage as LangChainHumanMessage
from langchain_core.messages import SystemMessage as LangChainSystemMessage
from langchain_core.messages import ToolMessage as LangChainToolMessage

from boagent.core.aicore.message.types import AIMessage
from boagent.core.aicore.message.types import AIMessageChunk
from boagent.core.aicore.message.types import HumanMessage
from boagent.core.aicore.message.types import Message
from boagent.core.aicore.message.types import SystemMessage
from boagent.core.aicore.message.types import ToolCall
from boagent.core.aicore.message.types import ToolCallDelta
from boagent.core.aicore.message.types import ToolMessage
from boagent.core.aicore.message.types import Usage


def _as_text(value: Any) -> str:
    """将消息内容中的文本值转换为字符串。"""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ''.join(
            _as_text(item.get('text', ''))
            for item in value
            if isinstance(item, dict) and item.get('type') in {'text', 'output_text'}
        )
    return ''


def _extract_reasoning(content: Any, additional_kwargs: Mapping[str, Any]) -> str:
    """从常见 LangChain/provider 字段提取 reasoning。"""
    values: list[str] = []
    if isinstance(content, list):
        for block in content:
            if not isinstance(block, Mapping):
                continue
            block_type = block.get('type')
            if block_type in {'reasoning', 'thinking', 'reasoning_content'}:
                values.append(_as_text(
                    block.get('text', block.get(block_type, ''))
                ))
            summary = block.get('summary')
            if isinstance(summary, list):
                values.extend(
                    _as_text(item.get('text', ''))
                    for item in summary
                    if isinstance(item, Mapping)
                    and item.get('type') in {'summary_text', 'text'}
                )
    for key in ('reasoning', 'thinking', 'reasoning_content'):
        value = additional_kwargs.get(key)
        if isinstance(value, str):
            values.append(value)
    return ''.join(value for value in values if value)


def _extract_safe_metadata(message: Any) -> dict[str, Any]:
    """提取有限的结构化元数据，避免复制敏感字段。"""
    response_metadata = getattr(message, 'response_metadata', {})
    if not isinstance(response_metadata, Mapping):
        return {}
    allowed = {'model_name', 'finish_reason', 'system_fingerprint'}
    return {
        key: value
        for key, value in response_metadata.items()
        if key in allowed and isinstance(value, (str, int, float, bool, type(None)))
    }


def _extract_usage(message: Any) -> Usage | None:
    """从 LangChain usage_metadata 提取使用量。"""
    raw = getattr(message, 'usage_metadata', None)
    if not isinstance(raw, Mapping):
        return None
    return Usage(
        input_tokens=raw.get('input_tokens'),
        output_tokens=raw.get('output_tokens'),
        total_tokens=raw.get('total_tokens'),
        reasoning_tokens=raw.get('reasoning_tokens')
        or _nested_reasoning_tokens(raw),
    )


def _nested_reasoning_tokens(raw: Mapping[str, Any]) -> int | None:
    """读取 LangChain 嵌套的 reasoning token 用量。"""
    details = raw.get('output_token_details')
    if not isinstance(details, Mapping):
        return None
    value = details.get('reasoning')
    return value if isinstance(value, int) else None


def _extract_tool_calls(message: Any) -> tuple[ToolCall, ...]:
    """将 LangChain tool_calls 转为平台工具调用。"""
    calls = getattr(message, 'tool_calls', ())
    result: list[ToolCall] = []
    for call in calls or ():
        if not isinstance(call, Mapping):
            continue
        arguments = call.get('args', call.get('arguments', {}))
        result.append(ToolCall(
            name=str(call.get('name', '')),
            arguments=arguments if isinstance(arguments, Mapping) else {},
            call_id=call.get('id'),
        ))
    return tuple(result)


def from_langchain_message(message: BaseMessage) -> Message:
    """将 LangChain 完整消息转换为平台消息。"""
    content = getattr(message, 'content', '')
    metadata = _extract_safe_metadata(message)
    if isinstance(message, LangChainAIMessage):
        kwargs = getattr(message, 'additional_kwargs', {})
        return AIMessage(
            content=_as_text(content),
            reasoning=_extract_reasoning(content, kwargs),
            tool_calls=_extract_tool_calls(message),
            usage=_extract_usage(message),
            finish_reason=metadata.get('finish_reason'),
            metadata=metadata,
        )
    if isinstance(message, LangChainHumanMessage):
        return HumanMessage(content=_as_text(content), metadata=metadata)
    if isinstance(message, LangChainSystemMessage):
        return SystemMessage(content=_as_text(content), metadata=metadata)
    if isinstance(message, LangChainToolMessage):
        return ToolMessage(
            content=_as_text(content),
            tool_call_id=getattr(message, 'tool_call_id', None),
            name=getattr(message, 'name', None),
            metadata=metadata,
        )
    return Message(content=_as_text(content), metadata=metadata)


def from_langchain_chunk(chunk: LangChainAIMessageChunk) -> AIMessageChunk:
    """将 LangChain AIMessageChunk 转换为平台增量消息。"""
    content = getattr(chunk, 'content', '')
    kwargs = getattr(chunk, 'additional_kwargs', {})
    metadata = _extract_safe_metadata(chunk)
    reasoning = _extract_reasoning(content, kwargs)
    tool_deltas = tuple(
        ToolCallDelta(
            name=call.get('name'),
            arguments_delta=str(call.get('args', '')),
            call_id=call.get('id'),
            index=call.get('index'),
        )
        for call in (getattr(chunk, 'tool_call_chunks', ()) or ())
        if isinstance(call, Mapping)
    )
    return AIMessageChunk(
        content_delta=_as_text(content),
        reasoning_delta=reasoning,
        tool_call_deltas=tool_deltas,
        usage=_extract_usage(chunk),
        finish_reason=metadata.get('finish_reason'),
        metadata=metadata,
    )


def _to_langchain_content_block(block: Mapping[str, Any]) -> dict[str, Any]:
    """Convert platform text/image blocks to LangChain standard blocks."""
    block_type = block.get('type')
    if block_type == 'text':
        return {'type': 'text', 'text': str(block.get('text', ''))}
    if block_type == 'image':
        return {
            'type': 'image_url',
            'image_url': {'url': str(block.get('url', ''))},
        }
    raise ValueError('unsupported HumanMessage content block')


def to_langchain_message(message: Message) -> BaseMessage:
    """将平台消息转换为 LangChain 消息。"""
    if isinstance(message, HumanMessage):
        content = [_to_langchain_content_block(block) for block in message.content_blocks]
        return LangChainHumanMessage(content=content or message.content)
    if isinstance(message, SystemMessage):
        return LangChainSystemMessage(content=message.content)
    if isinstance(message, ToolMessage):
        return LangChainToolMessage(
            content=message.content,
            tool_call_id=message.tool_call_id or '',
            name=message.name,
        )
    if isinstance(message, AIMessage):
        return LangChainAIMessage(
            content=message.content,
            tool_calls=[
                {
                    'name': call.name,
                    'args': dict(call.arguments),
                    'id': call.call_id,
                }
                for call in message.tool_calls
            ],
        )
    return LangChainChatMessage(role='generic', content=message.content)
