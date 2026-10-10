"""平台级内置工具显式注册入口。"""

from typing import TypeAlias

from boagent.builtin_tools.time import TimeTool
from boagent.core.aicore.tool import BaseAgentTool
from boagent.core.aicore.tool import ToolDefinitionError
from boagent.core.aicore.tool import to_langchain_tool
from boagent.core.aicore.tool.validation import validate_tool

BuiltinToolClass: TypeAlias = type[BaseAgentTool]

_BUILTIN_TOOL_CLASSES: tuple[BuiltinToolClass, ...] = (TimeTool,)
_builtin_registry: dict[str, BuiltinToolClass] = {}


def build_builtin_registry(
    classes: tuple[BuiltinToolClass, ...] = _BUILTIN_TOOL_CLASSES,
) -> dict[str, BuiltinToolClass]:
    """校验显式内置工具并构建新的进程内注册表。"""
    registry: dict[str, BuiltinToolClass] = {}
    names: dict[str, str] = {}
    for tool_class in classes:
        if not isinstance(tool_class, type) or not issubclass(tool_class, BaseAgentTool):
            raise ToolDefinitionError('builtin tool must inherit BaseAgentTool')
        tool = tool_class()
        if not tool.tool_id.strip():
            raise ToolDefinitionError('builtin tool_id is required')
        if tool.tool_id in registry:
            raise ToolDefinitionError(f'duplicate builtin tool_id: {tool.tool_id}')
        if tool.name in names:
            raise ToolDefinitionError(f'duplicate builtin tool name: {tool.name}')
        validate_tool(tool)
        to_langchain_tool(tool)
        registry[tool.tool_id] = tool_class
        names[tool.name] = tool.tool_id
    return registry


def initialize_builtin_registry(
    classes: tuple[BuiltinToolClass, ...] = _BUILTIN_TOOL_CLASSES,
) -> dict[str, BuiltinToolClass]:
    """校验并原子替换全局内置工具注册表。"""
    global _builtin_registry
    registry = build_builtin_registry(classes)
    _builtin_registry = registry
    return dict(registry)


def get_builtin_tool_class(tool_id: str) -> BuiltinToolClass | None:
    """按固定工具 ID 获取已注册的内置工具类。"""
    return _builtin_registry.get(tool_id)


def builtin_tool_classes() -> tuple[BuiltinToolClass, ...]:
    """返回显式声明的内置工具类。"""
    return _BUILTIN_TOOL_CLASSES


__all__ = [
    'BuiltinToolClass',
    'build_builtin_registry',
    'builtin_tool_classes',
    'get_builtin_tool_class',
    'initialize_builtin_registry',
]
