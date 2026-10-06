"""Agent 运行时协议和平台事件类型。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Protocol

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.tools import BaseTool

from boagent.core.aicore.message.types import Message

AgentTool = BaseTool | Any
AgentCreatorResult = Any


@dataclass(frozen=True, slots=True)
class AgentResult:
    """表示一次 Agent 完整执行结果。"""

    message: Message | None = None
    messages: tuple[Message, ...] = ()
    usage: Mapping[str, Any] = field(default_factory=dict)
    finish_reason: str | None = None


@dataclass(frozen=True, slots=True)
class RuntimeEvent:
    """表示与框架无关的 Agent 运行事件。"""

    kind: str
    data: Mapping[str, Any] = field(default_factory=dict)


class AgentRuntime(Protocol):
    """提供同步和异步完整调用、事件流的可执行 Agent 协议。"""

    def invoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult:
        """同步执行一轮消息并返回完整结果。"""

    def stream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> Iterator[RuntimeEvent]:
        """同步流式执行一轮消息并返回标准事件。"""

    async def ainvoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult:
        """执行一轮消息并返回完整结果。"""

    def astream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[RuntimeEvent]:
        """流式执行一轮消息并返回标准事件。"""


class AgentCreator(Protocol):
    """创建指定 Agent 类型的可调用工厂。"""

    def __call__(
        self,
        model: BaseChatModel,
        tools: Sequence[AgentTool] | None = None,
        **options: Any,
    ) -> AgentRuntime:
        """创建可执行 AgentRuntime。"""
