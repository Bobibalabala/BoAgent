"""Agent 工厂 Creator 协议。"""

from collections.abc import Callable
from collections.abc import Sequence
from typing import Any
from typing import Protocol

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.tools import BaseTool

AgentTool = BaseTool | Callable[..., Any] | dict[str, Any]
AgentCreatorResult = Any


class AgentCreator(Protocol):
    """创建指定 Agent 类型的可调用工厂。"""

    def __call__(
        self,
        model: BaseChatModel,
        tools: Sequence[AgentTool] | None = None,
        **options: Any,
    ) -> AgentCreatorResult:
        """创建 Agent 实例。

        :param model: 已创建的聊天模型。
        :param tools: 已创建并允许该 Agent 使用的工具。
        :return: 底层框架创建的 Agent 对象。
        """
