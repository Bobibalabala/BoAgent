"""AICore MCP 运行时配置。"""

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field
from enum import StrEnum
from types import MappingProxyType
import re
from typing import Any

from boagent.core.aicore.mcp.errors import MCPConfigError

_NAMESPACE_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


class MCPTransport(StrEnum):
    """支持的 MCP 传输类型。"""

    SSE = 'sse'
    STREAMABLE_HTTP = 'streamable_http'
    STDIO = 'stdio'


@dataclass(frozen=True, slots=True)
class MCPConfig:
    """描述创建 MCP Runtime 所需的显式连接配置。"""

    mcp_id: str
    transport: MCPTransport | str
    tool_namespace: str | None = None
    url: str | None = None
    command: str | None = None
    args: tuple[str, ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)
    cwd: str | None = None
    headers: Mapping[str, str] = field(default_factory=dict)
    timeout: float | None = None

    def __post_init__(self) -> None:
        """校验并冻结 MCP 连接配置。"""
        mcp_id = self.mcp_id.strip()
        if not mcp_id:
            raise MCPConfigError('mcp_id is required')
        try:
            transport = MCPTransport(self.transport)
        except ValueError as exc:
            raise MCPConfigError(
                f'unsupported MCP transport: {self.transport!r}'
            ) from exc
        if transport in {MCPTransport.SSE, MCPTransport.STREAMABLE_HTTP}:
            if not self.url or not self.url.strip():
                raise MCPConfigError(f'url is required for {transport.value}')
            if self.command is not None or self.args or self.env or self.cwd:
                raise MCPConfigError(
                    f'command, args, env, and cwd are only supported for '
                    f'{MCPTransport.STDIO.value}'
                )
        if transport is MCPTransport.STDIO:
            if not self.command or not self.command.strip():
                raise MCPConfigError('command is required for stdio')
            if self.url is not None or self.headers:
                raise MCPConfigError(
                    'url and headers are only supported for remote MCP transports'
                )
        if self.timeout is not None and self.timeout <= 0:
            raise MCPConfigError('timeout must be greater than zero')
        namespace = self._normalize_namespace()
        object.__setattr__(self, 'mcp_id', mcp_id)
        object.__setattr__(self, 'transport', transport)
        object.__setattr__(self, 'url', self.url.strip() if self.url else None)
        object.__setattr__(self, 'command', self.command.strip() if self.command else None)
        object.__setattr__(self, 'args', tuple(self.args))
        object.__setattr__(self, 'env', MappingProxyType(dict(self.env)))
        object.__setattr__(self, 'headers', MappingProxyType(dict(self.headers)))
        object.__setattr__(self, 'tool_namespace', namespace)

    def _normalize_namespace(self) -> str | None:
        if self.tool_namespace is None:
            return None
        namespace = self.tool_namespace.strip()
        if not namespace:
            return None
        if not _NAMESPACE_PATTERN.fullmatch(namespace):
            raise MCPConfigError(
                'tool_namespace must contain only letters, digits, and underscores '
                'and cannot start with a digit'
            )
        return namespace

    def safe_repr(self) -> str:
        """返回不包含连接凭据的诊断表示。"""
        return (
            f'MCPConfig(mcp_id={self.mcp_id!r}, transport={self.transport.value!r}, '
            f'tool_namespace={self.tool_namespace!r})'
        )
