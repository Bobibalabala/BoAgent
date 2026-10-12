"""MCP 管理应用服务。"""

import ipaddress
import re
from time import monotonic
from typing import Any
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPFactory
from boagent.core.aicore.mcp import MCPTransport
from boagent.core.aicore.mcp import MCPConnectionError
from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.config.settings import settings
from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.security.crypto import decrypt
from boagent.core.security.crypto import encrypt
from boagent.modules.mcp.infrastructure.orm import MCPORM
from boagent.modules.mcp.infrastructure.repo import MCPRepository
from boagent.modules.mcp.presentation.schemas import MCPCreateRequest
from boagent.modules.mcp.presentation.schemas import MCPDiscoveryResponse
from boagent.modules.mcp.presentation.schemas import MCPToolResponse
from boagent.modules.mcp.presentation.schemas import MCPUpdateRequest

_MCP_NOT_FOUND = 40430
_MCP_DISCOVERY_ERROR = 50230
_MCP_BAD_REQUEST = 40030
_NAMESPACE_PATTERN = r'^[A-Za-z_][A-Za-z0-9_]*$'
_MAX_TOOLS = 200
_MAX_SCHEMA_BYTES = 256 * 1024
_LOOPBACK_HOSTS = {'localhost', 'localhost.localdomain', 'metadata.google.internal'}


class MCPService:
    """编排 MCP 目录配置、生命周期和实时探测。"""

    def __init__(self, session: AsyncSession) -> None:
        self._mcps = MCPRepository(session)

    async def alist(
        self,
        *,
        keyword: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[MCPORM], int]:
        """列出未删除 MCP。"""
        return await self._mcps.alist_active_page(
            keyword=keyword,
            page=page,
            page_size=page_size,
        )

    async def aget(self, mcp_id: str) -> MCPORM:
        """获取未删除 MCP。"""
        mcp = await self._mcps.aget_by_mcp_id(mcp_id)
        if mcp is None or mcp.deleted_at is not None:
            raise NotFoundError('mcp not found', code=_MCP_NOT_FOUND)
        return mcp

    async def acreate(self, data: MCPCreateRequest, *, actor_id: str) -> MCPORM:
        """校验并创建 MCP 配置。"""
        values = data.model_dump()
        namespace = data.tool_namespace or await self._generate_namespace()
        self._validate_connection(values, namespace)
        await self._ensure_unique(data.name.strip(), namespace)
        timestamp = now_ms()
        mcp = MCPORM(
            mcp_id=new_id('mcp'),
            name=data.name.strip(),
            description=data.description.strip() if data.description else None,
            tool_namespace=namespace,
            transport=data.transport,
            url=data.url.strip() if data.url else None,
            command=data.command.strip() if data.command else None,
            args=list(data.args),
            env=dict(data.env),
            cwd=data.cwd,
            headers=_protect_headers(data.headers),
            auth_config=_protect_auth(data.auth_config),
            timeout=data.timeout,
            enabled=int(data.enabled),
            created_by=actor_id,
            created_at=timestamp,
            updated_at=timestamp,
        )
        await self._mcps.asave(mcp)
        return mcp

    async def aupdate(self, mcp_id: str, data: MCPUpdateRequest) -> MCPORM:
        """校验并部分更新 MCP 配置。"""
        mcp = await self.aget(mcp_id)
        values = {
            'name': data.name if data.name is not None else mcp.name,
            'description': data.description if data.description is not None else mcp.description,
            'tool_namespace': (
                data.tool_namespace if data.tool_namespace is not None else mcp.tool_namespace
            ),
            'transport': data.transport or mcp.transport,
            'url': data.url if data.url is not None else mcp.url,
            'command': data.command if data.command is not None else mcp.command,
            'args': data.args if data.args is not None else list(mcp.args or []),
            'env': data.env if data.env is not None else dict(mcp.env or {}),
            'cwd': data.cwd if data.cwd is not None else mcp.cwd,
            'headers': data.headers if data.headers is not None else dict(mcp.headers or {}),
            'auth_config': (
                data.auth_config if data.auth_config is not None else dict(mcp.auth_config or {})
            ),
            'timeout': data.timeout if data.timeout is not None else mcp.timeout,
        }
        self._validate_connection(values, values['tool_namespace'])
        await self._ensure_unique(
            str(values['name']).strip(),
            str(values['tool_namespace']),
            exclude_id=mcp_id,
        )
        mcp.name = str(values['name']).strip()
        mcp.description = values['description'].strip() if values['description'] else None
        mcp.tool_namespace = str(values['tool_namespace'])
        mcp.transport = str(values['transport'])
        mcp.url = values['url'].strip() if values['url'] else None
        mcp.command = values['command'].strip() if values['command'] else None
        mcp.args = list(values['args'])
        mcp.env = dict(values['env'])
        mcp.cwd = values['cwd']
        mcp.headers = _protect_headers(values['headers'])
        mcp.auth_config = _protect_auth(values['auth_config'])
        mcp.timeout = float(values['timeout'])
        if data.enabled is not None:
            mcp.enabled = int(data.enabled)
        mcp.updated_at = now_ms()
        return mcp

    async def aset_enabled(self, mcp_id: str, enabled: bool) -> MCPORM:
        """启用或停用 MCP。"""
        mcp = await self.aget(mcp_id)
        mcp.enabled = int(enabled)
        mcp.updated_at = now_ms()
        return mcp

    async def adelete(self, mcp_id: str) -> MCPORM:
        """软删除 MCP。"""
        mcp = await self.aget(mcp_id)
        mcp.deleted_at = now_ms()
        mcp.updated_at = mcp.deleted_at
        mcp.enabled = 0
        return mcp

    async def adiscover(self, mcp_id: str) -> MCPDiscoveryResponse:
        """连接启用 MCP 并返回受限的实时工具目录。"""
        mcp = await self.aget(mcp_id)
        if not mcp.enabled:
            raise ConflictError('mcp is disabled', code=40930)
        config = self._to_config(mcp)
        started = monotonic()
        runtime = None
        try:
            runtime = MCPFactory().create(
                config,
                auth=_resolve_auth_config(mcp.auth_config or {}),
            )
            descriptors = await runtime.aget_tool_catalog()
            if len(descriptors) > _MAX_TOOLS:
                raise MCPConnectionError('MCP tool catalog is too large')
            tools = [
                MCPToolResponse(
                    name=descriptor.name,
                    description=descriptor.description[:4000],
                    input_schema=_bounded_schema(descriptor.input_schema),
                )
                for descriptor in descriptors
            ]
            mcp.latest_discovery = {
                'tool_count': len(tools),
                'duration_ms': _duration_ms(started),
                'updated_at': now_ms(),
            }
            return MCPDiscoveryResponse(
                mcp_id=mcp.mcp_id,
                tools=tools,
                duration_ms=_duration_ms(started),
            )
        except (ConflictError, BadRequestError):
            raise
        except Exception as exc:
            raise ConflictError('mcp discovery failed', code=_MCP_DISCOVERY_ERROR) from exc
        finally:
            if runtime is not None:
                try:
                    await runtime.aclose()
                except Exception:
                    pass

    async def _generate_namespace(self) -> str:
        for _ in range(10):
            namespace = f'code_{new_id(length=8)}'
            if await self._mcps.aget_by_namespace(namespace) is None:
                return namespace
        raise ConflictError('cannot generate unique MCP namespace', code=40931)

    async def _ensure_unique(
        self,
        name: str,
        namespace: str,
        *,
        exclude_id: str | None = None,
    ) -> None:
        existing_name = await self._mcps.aget_by_name(name)
        existing_namespace = await self._mcps.aget_by_namespace(namespace)
        if existing_name is not None and existing_name.mcp_id != exclude_id and existing_name.deleted_at is None:
            raise ConflictError('mcp name already exists', code=40932)
        if (
            existing_namespace is not None
            and existing_namespace.mcp_id != exclude_id
            and existing_namespace.deleted_at is None
        ):
            raise ConflictError('mcp tool namespace already exists', code=40933)

    @staticmethod
    def _to_config(mcp: MCPORM) -> MCPConfig:
        return MCPConfig(
            mcp_id=mcp.mcp_id,
            transport=MCPTransport(mcp.transport),
            tool_namespace=mcp.tool_namespace,
            url=mcp.url,
            command=mcp.command,
            args=tuple(mcp.args or []),
            env=dict(mcp.env or {}),
            cwd=mcp.cwd,
            headers=_resolve_headers(mcp.headers or {}),
            timeout=mcp.timeout,
        )

    @staticmethod
    def _validate_connection(values: dict[str, Any], namespace: str | None) -> None:
        if not namespace or not re.fullmatch(_NAMESPACE_PATTERN, namespace):
            raise BadRequestError('invalid MCP tool namespace', code=_MCP_BAD_REQUEST)
        transport = values['transport']
        remote = transport in {'sse', 'streamable_http'}
        if remote:
            if not values.get('url'):
                raise BadRequestError('url is required for remote MCP', code=_MCP_BAD_REQUEST)
            if any(values.get(key) for key in ('command', 'args', 'env', 'cwd')):
                raise BadRequestError('stdio fields are not allowed for remote MCP', code=_MCP_BAD_REQUEST)
            validate_mcp_url(str(values['url']))
        else:
            if not values.get('command'):
                raise BadRequestError('command is required for stdio MCP', code=_MCP_BAD_REQUEST)
            if values.get('url') or values.get('headers'):
                raise BadRequestError('remote fields are not allowed for stdio MCP', code=_MCP_BAD_REQUEST)
            allowed = {
                item.strip()
                for item in settings.mcp_stdio_allowed_commands.split(',')
                if item.strip()
            }
            if allowed and str(values['command']) not in allowed:
                raise BadRequestError('stdio command is not allowed', code=_MCP_BAD_REQUEST)


def validate_mcp_url(url: str) -> None:
    """校验远程 MCP 地址的协议和目标可达性。

    默认按 SSRF 防护拒绝回环与私网地址；仅当 ``settings.mcp_allow_private_hosts``
    开启时（本地联调）放行。生产环境必须保持关闭。
    """
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise BadRequestError('MCP URL must use http or https', code=_MCP_BAD_REQUEST)
    if parsed.username or parsed.password or parsed.fragment:
        raise BadRequestError('MCP URL cannot contain credentials or fragment', code=_MCP_BAD_REQUEST)
    hostname = (parsed.hostname or '').lower()
    if hostname in _LOOPBACK_HOSTS and not settings.mcp_allow_private_hosts:
        raise BadRequestError('MCP URL host is not allowed', code=_MCP_BAD_REQUEST)
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return
    if not settings.mcp_allow_private_hosts and not address.is_global:
        raise BadRequestError('MCP URL host is not publicly routable', code=_MCP_BAD_REQUEST)


def _protect_headers(headers: dict[str, str]) -> dict[str, str]:
    return {
        key: _protect_secret(value) if _is_secret_key(key) and value else value
        for key, value in headers.items()
    }


def _protect_auth(auth_config: dict[str, Any]) -> dict[str, Any]:
    result = dict(auth_config)
    for key in ('token', 'api_key', 'secret', 'password'):
        value = result.get(key)
        if isinstance(value, str) and value:
            result[key] = _protect_secret(value)
    return result


def _protect_secret(value: str) -> str:
    """加密明文，更新已有配置时避免重复加密密文。"""
    try:
        decrypt(value)
    except Exception:
        return encrypt(value)
    return value


def _is_secret_key(key: str) -> bool:
    return key.lower().replace('-', '_') in {
        'authorization', 'proxy_authorization', 'api_key', 'x_api_key',
        'token', 'access_token', 'secret', 'password',
    }


def _resolve_headers(headers: dict[str, str]) -> dict[str, str]:
    """仅在连接建立前解密敏感请求头。"""
    resolved: dict[str, str] = {}
    for key, value in headers.items():
        if _is_secret_key(key):
            try:
                resolved[key] = decrypt(value)
            except Exception as exc:
                raise MCPConnectionError('MCP credential is invalid') from exc
        else:
            resolved[key] = value
    return resolved


def _resolve_auth_config(auth_config: dict[str, Any]) -> str | None:
    """解析 MCP 执行期认证值，不接受未解析的 credential reference。"""
    for key in ('token', 'api_key', 'secret', 'password'):
        value = auth_config.get(key)
        if isinstance(value, str) and value:
            try:
                return decrypt(value)
            except Exception as exc:
                raise MCPConnectionError('MCP credential is invalid') from exc
    if auth_config.get('token_ref') or auth_config.get('api_key_ref'):
        raise MCPConnectionError('MCP credential reference is unavailable')
    return None


def _bounded_schema(schema: dict[str, Any]) -> dict[str, Any]:
    import json
    encoded = json.dumps(schema, ensure_ascii=False)
    if len(encoded.encode()) > _MAX_SCHEMA_BYTES:
        raise MCPConnectionError('MCP input schema is too large')
    return schema


def _duration_ms(started: float) -> int:
    return max(0, round((monotonic() - started) * 1000))


__all__ = ['MCPService', 'validate_mcp_url']
