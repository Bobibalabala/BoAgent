"""HTTP Agent 工具运行时模板。"""

import ipaddress
from typing import Any

from urllib.parse import urlparse

from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.tool.base import BaseAgentTool
from boagent.core.aicore.tool.http_models import validate_input_schema
from boagent.core.infra.http_client import AsyncHttpClient
from boagent.core.infra.http_client import HttpResponse
from boagent.core.infra.http_client import HttpTimeout


class HttpApiToolConfig(BaseModel):
    """描述一个已校验的 HTTP Agent 工具运行配置。"""

    tool_id: str
    name: str
    description: str
    parameters: list[Any]
    input_schema: dict[str, Any]
    url: str
    method: str = 'GET'
    parameter_mapping: dict[str, dict[str, str]] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict)
    response_mode: str = 'auto'
    timeout: float = 30


class HttpApiTool(BaseAgentTool):
    """根据运行时配置调用外部 HTTP API。"""

    def __init__(self, config: HttpApiToolConfig) -> None:
        self._validate_url(config.url)
        self._config = config
        self.tool_id = config.tool_id
        self.name = config.name
        self.description = config.description
        self.args_schema = validate_input_schema(
            config.parameters,
            config.input_schema,
        )

    @staticmethod
    def _validate_url(url: str) -> None:
        """拒绝非 HTTP(S) 或包含凭据的地址。"""
        parsed = urlparse(url)
        if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
            raise ValueError('tool URL must use http or https')
        if parsed.username or parsed.password or parsed.fragment:
            raise ValueError('tool URL cannot contain credentials or fragment')
        hostname = (parsed.hostname or '').lower()
        if hostname in {'localhost', 'localhost.localdomain', 'metadata.google.internal'}:
            raise ValueError('tool URL host is not allowed')
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            return
        if not address.is_global:
            raise ValueError('tool URL host is not publicly routable')

    async def arun(self, **kwargs: Any) -> Any:
        """校验参数并异步调用外部 HTTP API。"""
        response = await self.arun_response(**kwargs)
        return _response_value(response)

    async def arun_response(self, **kwargs: Any) -> HttpResponse:
        """执行请求并保留状态码和截断信息供诊断调用。"""
        arguments = self.args_schema.model_validate(kwargs).model_dump(exclude_unset=True)
        request_kwargs: dict[str, Any] = {
            'headers': self._config.headers,
            'response_mode': self._config.response_mode,
            'raise_for_status': True,
            'timeout': HttpTimeout(total=self._config.timeout),
        }
        mapped = self._map_arguments(arguments)
        request_kwargs.update(mapped)
        async with AsyncHttpClient() as client:
            return await client.request(
                self._config.method,
                request_kwargs.pop('url', self._config.url),
                **request_kwargs,
            )

    def _map_arguments(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """将已校验参数放入配置声明的 HTTP 位置。"""
        result: dict[str, Any] = {}
        for parameter_name, value in arguments.items():
            mapping = self._config.parameter_mapping.get(
                parameter_name,
                {
                    'location': (
                        'json'
                        if self._config.method != 'GET'
                        else 'query'
                    ),
                    'name': parameter_name,
                },
            )
            location = mapping.get('location')
            target = mapping.get('name', parameter_name)
            if location == 'query':
                result.setdefault('params', {})[target] = value
            elif location == 'json':
                result.setdefault('json', {})[target] = value
            elif location == 'header':
                result.setdefault('headers', {})[target] = str(value)
            elif location == 'path':
                result['url'] = self._config.url.replace('{' + target + '}', str(value))
            else:
                raise ValueError(f'unsupported HTTP parameter location: {location}')
        return result


def _response_value(response: HttpResponse) -> Any:
    """提取 HTTP 客户端统一响应的可序列化内容。"""
    return response.body


__all__ = ['HttpApiTool', 'HttpApiToolConfig']
