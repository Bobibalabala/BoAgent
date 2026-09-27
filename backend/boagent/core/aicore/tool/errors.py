"""AICore 工具定义和转换错误。"""


class ToolError(Exception):
    """AICore 工具错误基类。"""


class ToolDefinitionError(ToolError):
    """工具定义无效。"""


class ToolConversionError(ToolError):
    """工具转换为 Agent 工具对象失败。"""
