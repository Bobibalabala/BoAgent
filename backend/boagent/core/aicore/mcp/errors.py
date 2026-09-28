"""AICore MCP 运行时错误。"""


class MCPError(Exception):
    """AICore MCP 运行时错误基类。"""


class MCPConfigError(MCPError):
    """MCP 配置无效。"""


class MCPConnectionError(MCPError):
    """MCP Server 连接或工具发现失败。"""


class MCPToolSelectionError(MCPError):
    """MCP 工具白名单无效。"""


class MCPToolConversionError(MCPError):
    """MCP 工具转换为 LangChain 工具失败。"""


class MCPResourceError(MCPError):
    """MCP 资源释放或 Runtime 状态错误。"""
