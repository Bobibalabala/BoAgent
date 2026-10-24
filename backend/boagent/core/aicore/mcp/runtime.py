"""AICore MCP 运行时与 LangChain 适配。"""

from collections.abc import Collection
from dataclasses import dataclass
import logging
import re
from typing import Any
from typing import Protocol

from fastmcp.client import Client
from fastmcp.client.transports import SSETransport
from fastmcp.client.transports import StdioTransport
from fastmcp.client.transports import StreamableHttpTransport
from langchain_core.tools import BaseTool
from langchain.mcp import MCPAdapter

from boagent.core.aicore.mcp.config import MCPConfig
from boagent.core.aicore.mcp.config import MCPTransport
from boagent.core.aicore.mcp.errors import MCPConnectionError
from boagent.core.aicore.mcp.errors import MCPResourceError
from boagent.core.aicore.mcp.errors import MCPToolConversionError
from boagent.core.aicore.mcp.errors import MCPToolSelectionError


logger = logging.getLogger(__name__)


_TOOL_NAME_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_]*$')


class MCPAdapterProtocol(Protocol):
    """定义 AICore 使用的 MCPAdapter 最小接口。"""

    async def __aenter__(self) -> 'MCPAdapterProtocol':
        """持有 MCP 客户端资源。"""

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: Any,
    ) -> None:
        """释放 MCP 客户端资源。"""

    async def list_tools(self) -> list[BaseTool]:
        """发现 MCP Server 工具。"""


@dataclass(frozen=True, slots=True)
class MCPToolDescriptor:
    """描述 MCP Server 广告的一个工具。"""

    name: str
    description: str
    input_schema: dict[str, Any]


class MCPRuntime:
    """发现 MCP 工具并转换为可绑定的 LangChain 工具。"""

    def __init__(
        self,
        config: MCPConfig,
        adapter: MCPAdapterProtocol,
    ) -> None:
        """绑定 MCP 配置和适配器。"""
        self.config = config
        self._adapter = adapter
        self._tools: list[BaseTool] | None = None
        self._entered = False
        self._closed = False

    async def aget_tool_catalog(self) -> list[MCPToolDescriptor]:
        """获取 MCP Server 当前发现到的全部工具目录。"""
        tools = await self._aget_discovered_tools()
        return [self._describe_tool(tool) for tool in tools]

    async def aget_tools(
        self,
        allowed_tools: Collection[str] | None = None,
    ) -> list[BaseTool]:
        """筛选工具并返回可直接绑定到 Agent 的 LangChain 工具。

        :param allowed_tools: MCP 原始工具名白名单；None 表示全部，空集合表示无工具。
        """
        tools = await self._aget_discovered_tools()
        available_names = {tool.name for tool in tools}
        selected = tools
        if allowed_tools is not None:
            requested_names = set(allowed_tools)
            if '*' in requested_names:
                if len(requested_names) != 1:
                    concrete_names = ', '.join(sorted(requested_names - {'*'}))
                    raise MCPToolSelectionError(
                        f'wildcard cannot be combined with tools for MCP '
                        f'{self.config.mcp_id!r}: {concrete_names}'
                    )
            else:
                missing = requested_names - available_names
                if missing:
                    names = ', '.join(sorted(missing))
                    raise MCPToolSelectionError(
                        f'unknown tools for MCP {self.config.mcp_id!r}: {names}'
                    )
                selected = [tool for tool in tools if tool.name in requested_names]
        executable_tools = [self._namespace_tool(tool) for tool in selected]
        exposed_names = [tool.name for tool in executable_tools]
        if len(exposed_names) != len(set(exposed_names)):
            duplicates = sorted(
                name for name in set(exposed_names) if exposed_names.count(name) > 1
            )
            raise MCPToolConversionError(
                f'duplicate exposed MCP tool names for {self.config.mcp_id!r}: '
                f'{", ".join(duplicates)}'
            )
        return executable_tools

    async def aclose(self) -> None:
        """释放 MCP 适配器资源。"""
        if self._closed:
            return
        if not self._entered:
            self._closed = True
            return
        try:
            await self._adapter.__aexit__(None, None, None)
        except Exception as exc:
            raise MCPResourceError(
                f'failed to close MCP runtime {self.config.mcp_id!r}'
            ) from exc
        finally:
            self._closed = True

    async def _aget_discovered_tools(self) -> list[BaseTool]:
        if self._closed:
            raise MCPResourceError(
                f'MCP runtime {self.config.mcp_id!r} is already closed'
            )
        if not self._entered:
            try:
                await self._adapter.__aenter__()
                self._entered = True
            except Exception as exc:
                raise MCPConnectionError(
                    f'failed to connect to MCP {self.config.mcp_id!r}'
                ) from exc
        if self._tools is None:
            try:
                self._tools = await self._adapter.list_tools()
            except Exception as exc:
                raise MCPConnectionError(
                    f'failed to discover tools from MCP {self.config.mcp_id!r}'
                ) from exc
        return self._tools

    @staticmethod
    def _describe_tool(tool: BaseTool) -> MCPToolDescriptor:
        args_schema = tool.args_schema
        if hasattr(args_schema, 'model_json_schema'):
            schema = args_schema.model_json_schema()
        elif isinstance(args_schema, dict):
            schema = dict(args_schema)
        else:
            schema = dict(tool.args)
        return MCPToolDescriptor(
            name=tool.name,
            description=tool.description or '',
            input_schema=schema,
        )

    def _namespace_tool(self, tool: BaseTool) -> BaseTool:
        original_name = tool.name
        exposed_name = original_name
        if self.config.tool_namespace:
            exposed_name = f'{self.config.tool_namespace}_{original_name}'
        if not _is_valid_tool_name(exposed_name):
            raise MCPToolConversionError(
                f'invalid exposed MCP tool name: {exposed_name!r}'
            )
        try:
            return tool.model_copy(
                update={
                    'name': exposed_name,
                    'coroutine': self._safe_coroutine(tool),
                    'func': self._safe_function(tool),
                    'handle_tool_error': False,
                },
            )
        except (AttributeError, TypeError, ValueError) as exc:
            raise MCPToolConversionError(
                f'cannot rename MCP tool {original_name!r}'
            ) from exc

    def _safe_coroutine(self, tool: BaseTool) -> Any:
        async def invoke(**kwargs: Any) -> Any:
            try:
                return await tool.ainvoke(kwargs)
            except Exception as exc:
                return self._handle_tool_error(exc)

        return invoke

    def _safe_function(self, tool: BaseTool) -> Any:
        def invoke(**kwargs: Any) -> Any:
            try:
                return tool.invoke(kwargs)
            except Exception as exc:
                return self._handle_tool_error(exc)

        return invoke
    def _handle_tool_error(self, error: Exception) -> str:
        """将 MCP 工具故障转换为 Agent 可继续处理的工具结果。"""
        logger.warning(
            'MCP tool call failed for %r (%s)',
            self.config.mcp_id,
            type(error).__name__,
        )
        return (
            f'MCP server {self.config.mcp_id!r} is temporarily unavailable. '
            'This tool call could not be completed; continue without this tool '
            'and explain the limitation if it matters to the user.'
        )


class MCPFactory:
    """根据显式 MCP 配置创建 MCP Runtime。"""

    def create(
        self,
        config: MCPConfig,
        *,
        auth: Any = None,
    ) -> MCPRuntime:
        """根据传输配置创建 MCP Client 和 Runtime。

        :param auth: 执行期解析的认证依赖，不写入 MCPConfig。
        """
        try:
            client = self._create_client(config, auth=auth)
            return MCPRuntime(config, MCPAdapter(client))
        except Exception as exc:
            raise MCPConnectionError(
                f'failed to initialize {config.safe_repr()}'
            ) from exc

    @staticmethod
    def _create_client(
        config: MCPConfig,
        *,
        auth: Any,
    ) -> Client[Any]:
        if config.transport is MCPTransport.SSE:
            transport_kwargs: dict[str, Any] = {
                'url': config.url,
                'headers': dict(config.headers),
                'auth': auth,
            }
            if config.timeout is not None:
                transport_kwargs['sse_read_timeout'] = config.timeout
            transport = SSETransport(**transport_kwargs)
        elif config.transport is MCPTransport.STREAMABLE_HTTP:
            transport = StreamableHttpTransport(
                url=config.url,
                headers=dict(config.headers),
                auth=auth,
            )
        else:
            transport = StdioTransport(
                command=config.command,
                args=list(config.args),
                env=dict(config.env),
                cwd=config.cwd,
            )
        if config.timeout is None:
            return Client(transport, name=config.mcp_id)
        return Client(transport, name=config.mcp_id, timeout=config.timeout)


def create(
    config: MCPConfig,
    *,
    auth: Any = None,
) -> MCPRuntime:
    """使用默认 MCPFactory 创建 MCP Runtime。"""
    return MCPFactory().create(config, auth=auth)


def _is_valid_tool_name(name: str) -> bool:
    return bool(_TOOL_NAME_PATTERN.fullmatch(name))
