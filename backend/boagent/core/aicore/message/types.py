"""平台统一的 AI 消息类型和 LangChain 转换。"""

from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Mapping



@dataclass(frozen=True, slots=True)
class ToolCall:
    """表示一次完整的工具调用。"""

    name: str
    arguments: Mapping[str, Any] = field(default_factory=dict)
    call_id: str | None = None


@dataclass(frozen=True, slots=True)
class ToolCallDelta:
    """表示流式工具调用增量。"""

    name: str | None = None
    arguments_delta: str = ''
    call_id: str | None = None
    index: int | None = None


@dataclass(frozen=True, slots=True)
class Usage:
    """表示模型使用量。"""

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    reasoning_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class Message:
    """平台统一的基础消息。"""

    content: str = ''
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class HumanMessage(Message):
    """用户消息，支持 LangChain 标准文本和多模态 content blocks。"""

    content_blocks: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True, slots=True)
class SystemMessage(Message):
    """系统消息。"""


@dataclass(frozen=True, slots=True)
class ToolMessage(Message):
    """工具结果消息。"""

    tool_call_id: str | None = None
    name: str | None = None


@dataclass(frozen=True, slots=True)
class AIMessage(Message):
    """平台统一的 AI 完整消息。"""

    reasoning: str = ''
    tool_calls: tuple[ToolCall, ...] = ()
    usage: Usage | None = None
    finish_reason: str | None = None


@dataclass(frozen=True, slots=True)
class AIMessageChunk:
    """平台统一的 AI 流式消息增量。"""

    content_delta: str = ''
    reasoning_delta: str = ''
    tool_call_deltas: tuple[ToolCallDelta, ...] = ()
    usage: Usage | None = None
    finish_reason: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
