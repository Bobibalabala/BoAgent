"""将 AICore 工具转换为 LangChain 工具。"""

from collections.abc import Callable
import inspect
from typing import Any

from langchain_core.tools import StructuredTool

from boagent.core.aicore.tool.base import BaseAgentTool
from boagent.core.aicore.tool.errors import ToolConversionError
from boagent.core.aicore.tool.errors import ToolDefinitionError
from boagent.core.aicore.tool.http import HttpApiTool
from boagent.core.aicore.tool.http import HttpApiToolConfig
from boagent.core.aicore.tool.validation import validate_tool


def to_langchain_tool(tool: BaseAgentTool) -> StructuredTool:
    """将 BaseAgentTool 转换为 LangChain StructuredTool。"""
    validate_tool(tool)
    kwargs: dict[str, Any] = {
        'name': tool.name,
        'description': tool.description,
        'args_schema': tool.args_schema,
        'return_direct': tool.return_direct,
        'response_format': tool.response_format,
        'handle_tool_error': tool.handle_tool_error,
        'handle_validation_error': tool.handle_validation_error,
    }
    if _has_concrete_method(tool, 'run'):
        kwargs['func'] = tool.run
    if _has_concrete_method(tool, 'arun'):
        kwargs['coroutine'] = tool.arun
    try:
        return StructuredTool.from_function(**kwargs)
    except Exception as exc:
        raise ToolConversionError(
            f'failed to convert tool {tool.name!r} to LangChain StructuredTool'
        ) from exc


def create_tool(tool: BaseAgentTool) -> StructuredTool:
    """创建可绑定到 Agent 的 LangChain 工具。"""
    return to_langchain_tool(tool)


def create_builtin_tool(tool_class: type[BaseAgentTool]) -> BaseAgentTool:
    """实例化并校验一个已注册的内置工具类。"""
    if not isinstance(tool_class, type) or not issubclass(tool_class, BaseAgentTool):
        raise ToolDefinitionError('builtin tool must inherit BaseAgentTool')
    tool = tool_class()
    validate_tool(tool)
    return tool


def create_http_tool(config: HttpApiToolConfig) -> BaseAgentTool:
    """根据已校验配置创建 HTTP 工具模板实例。"""
    tool = HttpApiTool(config)
    validate_tool(tool)
    return tool


def _has_concrete_method(tool: BaseAgentTool, name: str) -> bool:
    method = getattr(type(tool), name, None)
    base_method = getattr(BaseAgentTool, name)
    return method is not None and method is not base_method


def agent_tool(
    *,
    name: str,
    description: str,
    args_schema: type,
    return_direct: bool = False,
    response_format: str = 'content',
) -> Callable[[Callable[..., Any]], BaseAgentTool]:
    """将函数声明为 AICore Agent 工具。"""

    def decorator(function: Callable[..., Any]) -> BaseAgentTool:
        execution_method = 'arun' if inspect.iscoroutinefunction(function) else 'run'
        tool_class = type(
            f'{function.__name__.title()}AgentTool',
            (BaseAgentTool,),
            {
                'name': name,
                'description': description,
                'args_schema': args_schema,
                'return_direct': return_direct,
                'response_format': response_format,
                execution_method: staticmethod(function),
            },
        )
        tool = tool_class()
        validate_tool(tool)
        return tool

    return decorator
