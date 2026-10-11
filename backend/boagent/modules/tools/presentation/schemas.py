"""工具目录请求与响应模型。"""

from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


ToolType = Literal['builtin', 'http']


class HttpParameterDefinition(BaseModel):
    """自定义 HTTP 工具的输入参数定义。"""

    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=500)
    type: Literal['string', 'integer', 'number', 'boolean']
    required: bool = True
    default: Any = None


class HttpToolConfig(BaseModel):
    """自定义 HTTP 工具的请求配置。"""

    model_config = ConfigDict(extra='forbid')

    url: str = Field(min_length=1, max_length=2048)
    method: Literal['GET', 'POST', 'PATCH', 'PUT', 'DELETE'] = 'GET'
    parameters: list[HttpParameterDefinition] = Field(default_factory=list, max_length=32)
    parameter_mapping: dict[str, dict[str, str]] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict, max_length=32)
    auth: dict[str, Any] | None = None
    response_mode: Literal['auto', 'json', 'text', 'bytes'] = 'auto'
    timeout: float = Field(default=30, gt=0, le=120)


class ToolCreateRequest(BaseModel):
    """创建自定义 HTTP 工具请求。"""

    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=1000)
    config: HttpToolConfig


class ToolUpdateRequest(BaseModel):
    """更新自定义 HTTP 工具请求。"""

    model_config = ConfigDict(extra='forbid')

    name: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, min_length=1, max_length=1000)
    config: HttpToolConfig | None = None


class ToolTestRequest(BaseModel):
    """已保存工具的一次测试调用。"""

    model_config = ConfigDict(extra='forbid')

    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolTestResponse(BaseModel):
    """工具测试结果，不包含请求配置或凭据。"""

    tool_id: str
    success: bool
    status_code: int | None = None
    duration_ms: int
    response: Any = None
    truncated: bool = False
    error: str | None = None


class ToolResponse(BaseModel):
    """工具目录安全响应。"""

    tool_id: str
    tool_type: ToolType
    name: str
    description: str
    input_schema: dict[str, Any]
    config: dict[str, Any]
    enabled: bool
    implementation_available: bool
    version: int


class ToolCatalogItem(BaseModel):
    """工具绑定目录中的安全展示项。"""

    tool_id: str
    tool_type: ToolType
    name: str
    description: str
    enabled: bool
    implementation_available: bool
    version: int


class ToolCatalogResponse(BaseModel):
    """分页工具目录响应。"""

    items: list[ToolCatalogItem]
    total: int


def tool_to_catalog_item(tool: Any) -> ToolCatalogItem:
    """将目录记录转换为不包含运行配置的展示项。"""
    return ToolCatalogItem(
        tool_id=tool.tool_id,
        tool_type=tool.tool_type,
        name=tool.name,
        description=tool.description,
        enabled=bool(tool.enabled),
        implementation_available=bool(tool.implementation_available),
        version=tool.version,
    )


def _safe_config(config: dict[str, Any]) -> dict[str, Any]:
    """返回不含明文认证值的工具配置。"""
    safe = dict(config)
    headers = safe.get('headers')
    if isinstance(headers, dict):
        safe['headers'] = {
            key: '[configured]'
            if key.lower() in {'authorization', 'proxy-authorization', 'x-api-key', 'api-key'}
            else value
            for key, value in headers.items()
        }
    auth = safe.get('auth')
    if isinstance(auth, dict):
        safe['auth'] = {
            key: value
            for key, value in auth.items()
            if key.endswith('_ref')
        }
    return safe


def tool_to_response(tool: Any) -> ToolResponse:
    """将工具目录记录转换为安全响应。"""
    return ToolResponse(
        tool_id=tool.tool_id,
        tool_type=tool.tool_type,
        name=tool.name,
        description=tool.description,
        input_schema=tool.input_schema or {},
        config=_safe_config(tool.config or {}),
        enabled=bool(tool.enabled),
        implementation_available=bool(tool.implementation_available),
        version=tool.version,
    )


__all__ = [
    'HttpParameterDefinition',
    'HttpToolConfig',
    'ToolCatalogItem',
    'ToolCatalogResponse',
    'ToolCreateRequest',
    'ToolResponse',
    'ToolTestRequest',
    'ToolTestResponse',
    'ToolType',
    'ToolUpdateRequest',
    'tool_to_catalog_item',
    'tool_to_response',
]
