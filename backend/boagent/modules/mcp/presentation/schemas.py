"""MCP 管理请求、响应和安全转换模型。"""

from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


Transport = Literal['sse', 'streamable_http', 'stdio']


class MCPCreateRequest(BaseModel):
    """创建 MCP 连接配置。"""

    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    tool_namespace: str | None = Field(default=None, max_length=64)
    transport: Transport
    url: str | None = Field(default=None, max_length=2048)
    command: str | None = Field(default=None, max_length=512)
    args: list[str] = Field(default_factory=list, max_length=64)
    env: dict[str, str] = Field(default_factory=dict, max_length=64)
    cwd: str | None = Field(default=None, max_length=2048)
    headers: dict[str, str] = Field(default_factory=dict, max_length=64)
    auth_config: dict[str, Any] = Field(default_factory=dict)
    timeout: float = Field(default=30, gt=0, le=600)
    enabled: bool = True


class MCPUpdateRequest(BaseModel):
    """部分更新 MCP 连接配置。"""

    model_config = ConfigDict(extra='forbid')

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    tool_namespace: str | None = Field(default=None, max_length=64)
    transport: Transport | None = None
    url: str | None = Field(default=None, max_length=2048)
    command: str | None = Field(default=None, max_length=512)
    args: list[str] | None = Field(default=None, max_length=64)
    env: dict[str, str] | None = Field(default=None, max_length=64)
    cwd: str | None = Field(default=None, max_length=2048)
    headers: dict[str, str] | None = Field(default=None, max_length=64)
    auth_config: dict[str, Any] | None = None
    timeout: float | None = Field(default=None, gt=0, le=600)
    enabled: bool | None = None


class MCPResponse(BaseModel):
    """MCP 安全响应，不包含秘密。"""

    mcp_id: str
    name: str
    description: str | None
    tool_namespace: str
    transport: Transport
    url: str | None
    command: str | None
    args: list[str]
    cwd: str | None
    timeout: float
    enabled: bool
    credential_configured: bool
    headers: dict[str, str]
    created_at: int
    updated_at: int


class MCPToolResponse(BaseModel):
    """实时发现的工具摘要。"""

    name: str
    description: str
    input_schema: dict[str, Any]


class MCPDiscoveryResponse(BaseModel):
    """实时 MCP 工具目录响应。"""

    mcp_id: str
    tools: list[MCPToolResponse]
    duration_ms: int
    server_info: dict[str, Any] | None = None


def mcp_to_response(mcp: Any) -> MCPResponse:
    """将 ORM 记录转换为安全响应。"""
    headers = {
        key: '[configured]' if _is_secret_key(key) else value
        for key, value in (mcp.headers or {}).items()
    }
    configured = bool(mcp.auth_config or any(_is_secret_key(key) for key in headers))
    return MCPResponse(
        mcp_id=mcp.mcp_id,
        name=mcp.name,
        description=mcp.description,
        tool_namespace=mcp.tool_namespace,
        transport=mcp.transport,
        url=mcp.url,
        command=mcp.command,
        args=list(mcp.args or []),
        cwd=mcp.cwd,
        timeout=mcp.timeout,
        enabled=bool(mcp.enabled),
        credential_configured=configured,
        headers=headers,
        created_at=mcp.created_at,
        updated_at=mcp.updated_at,
    )


def _is_secret_key(key: str) -> bool:
    normalized = key.lower().replace('-', '_')
    return normalized in {
        'authorization', 'proxy_authorization', 'api_key', 'x_api_key',
        'token', 'access_token', 'secret', 'password',
    }


__all__ = [
    'MCPCreateRequest',
    'MCPDiscoveryResponse',
    'MCPResponse',
    'MCPToolResponse',
    'MCPUpdateRequest',
    'Transport',
    'mcp_to_response',
]
