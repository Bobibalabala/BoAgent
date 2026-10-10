"""AICore 工具模板。"""

from collections.abc import Callable
from typing import Any
from typing import ClassVar
from typing import Literal

from pydantic import BaseModel

ToolErrorHandler = bool | str | Callable[..., str]
ToolResponseFormat = Literal['content', 'content_and_artifact']


class BaseAgentTool:
    """定义可转换为 LangChain 工具的 Agent 工具模板。"""

    tool_id: ClassVar[str] = ''
    name: ClassVar[str] = ''
    description: ClassVar[str] = ''
    args_schema: ClassVar[type[BaseModel] | None] = None
    return_direct: ClassVar[bool] = False
    response_format: ClassVar[ToolResponseFormat] = 'content'
    handle_tool_error: ClassVar[ToolErrorHandler] = False
    handle_validation_error: ClassVar[ToolErrorHandler] = False

    def run(self, **kwargs: Any) -> Any:
        """同步执行工具。"""
        raise NotImplementedError

    async def arun(self, **kwargs: Any) -> Any:
        """异步执行工具。"""
        return self.run(**kwargs)
