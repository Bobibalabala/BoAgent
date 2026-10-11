"""工具目录应用服务。"""

import ipaddress
from time import monotonic
from typing import Any
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.builtin_tools.registry import get_builtin_tool_class
from boagent.builtin_tools.registry import initialize_builtin_registry
from boagent.core.aicore.tool import HttpApiToolConfig
from boagent.core.aicore.tool import create_builtin_tool
from boagent.core.aicore.tool import create_http_tool
from boagent.core.aicore.tool.http_models import build_input_model
from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.modules.tools.domain.errors import ToolConflictError
from boagent.modules.tools.infrastructure.orm import ToolORM
from boagent.modules.tools.infrastructure.repo import ToolRepository
from boagent.modules.tools.presentation.schemas import HttpToolConfig
from boagent.modules.tools.presentation.schemas import ToolTestResponse

_TOOL_NOT_FOUND = 40420


class ToolService:
    """编排工具目录和自定义 HTTP 工具用例。"""

    def __init__(self, session: AsyncSession) -> None:
        self._tools = ToolRepository(session)

    async def alist(
        self,
        *,
        admin: bool = False,
        keyword: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ToolORM], int]:
        """查询工具目录，普通目录包含所有已启用工具。"""
        if admin:
            return await self._tools.alist_active_page(
                keyword=keyword,
                page=page,
                page_size=page_size,
            )
        return await self._tools.alist_enabled_page(
            keyword=keyword,
            page=page,
            page_size=page_size,
        )

    async def aget(self, tool_id: str, *, admin: bool = True) -> ToolORM:
        """按 ID 获取工具，普通用户只能读取可用工具。"""
        tool = await self._tools.aget_by_tool_id(tool_id)
        if (
            tool is None
            or tool.deleted_at is not None
            or (
                not admin
                and (not tool.enabled or not tool.implementation_available)
            )
        ):
            raise NotFoundError('tool not found', code=_TOOL_NOT_FOUND)
        return tool

    async def acreate_http(
        self,
        *,
        name: str,
        description: str,
        config: HttpToolConfig,
        actor_id: str,
    ) -> ToolORM:
        """创建自定义 HTTP 工具。"""
        normalized_name = name.strip()
        validate_http_url(config.url)
        await self._ensure_name_available(normalized_name)
        input_model = build_input_model(config.parameters)
        _validate_parameter_mappings(config)
        timestamp = now_ms()
        tool = ToolORM(
            tool_id=new_id('tool'),
            tool_type='http',
            name=normalized_name,
            description=description.strip(),
            input_schema=input_model.model_json_schema(),
            config={
                **config.model_dump(mode='json'),
                'parameters': [
                    parameter.model_dump(mode='json')
                    for parameter in config.parameters
                ],
            },
            enabled=1,
            implementation_available=1,
            version=1,
            created_by=actor_id,
            created_at=timestamp,
            updated_at=timestamp,
        )
        await self._tools.asave(tool)
        return tool

    async def aupdate_http(
        self,
        tool_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        config: HttpToolConfig | None = None,
    ) -> ToolORM:
        """更新自定义 HTTP 工具。"""
        tool = await self.aget(tool_id)
        if tool.tool_type != 'http':
            raise ToolConflictError('builtin tool cannot be edited')
        if name is not None:
            normalized_name = name.strip()
            await self._ensure_name_available(normalized_name, exclude_id=tool_id)
            tool.name = normalized_name
        if description is not None:
            tool.description = description.strip()
        if config is not None:
            validate_http_url(config.url)
            input_model = build_input_model(config.parameters)
            _validate_parameter_mappings(config)
            tool.input_schema = input_model.model_json_schema()
            tool.config = {
                **config.model_dump(mode='json'),
                'parameters': [
                    parameter.model_dump(mode='json')
                    for parameter in config.parameters
                ],
            }
        tool.version += 1
        tool.updated_at = now_ms()
        return tool

    async def aset_enabled(self, tool_id: str, enabled: bool) -> ToolORM:
        """切换工具目录开放状态。"""
        tool = await self.aget(tool_id)
        tool.enabled = int(enabled)
        tool.updated_at = now_ms()
        return tool

    async def atest(
        self,
        tool_id: str,
        arguments: dict[str, Any],
    ) -> ToolTestResponse:
        """执行一次已保存工具调用，复用运行时实例化和输入校验。"""
        tool = await self.aget(tool_id)
        if not tool.enabled or not tool.implementation_available:
            raise ToolConflictError('tool is unavailable')
        started = monotonic()
        try:
            initialize_builtin_registry()
            if tool.tool_type == 'builtin':
                tool_class = get_builtin_tool_class(tool.tool_id)
                if tool_class is None:
                    raise ToolConflictError('builtin tool is unavailable')
                result = await create_builtin_tool(tool_class).arun(**arguments)
                return ToolTestResponse(
                    tool_id=tool.tool_id,
                    success=True,
                    duration_ms=_duration_ms(started),
                    response=result,
                )
            if tool.tool_type != 'http':
                raise ToolConflictError('unsupported tool type')
            config = dict(tool.config or {})
            validate_http_url(config['url'])
            runtime_config = HttpApiToolConfig(
                tool_id=tool.tool_id,
                name=tool.name,
                description=tool.description,
                parameters=config.get('parameters', []),
                input_schema=tool.input_schema or {},
                url=config['url'],
                method=config.get('method', 'GET'),
                parameter_mapping=config.get('parameter_mapping', {}),
                headers=config.get('headers', {}),
                response_mode=config.get('response_mode', 'auto'),
                timeout=config.get('timeout', 30),
            )
            result = await create_http_tool(runtime_config).arun_response(**arguments)
            return ToolTestResponse(
                tool_id=tool.tool_id,
                success=True,
                status_code=result.status_code,
                duration_ms=_duration_ms(started),
                response=result.body,
                truncated=result.is_truncated,
            )
        except ToolConflictError:
            raise
        except Exception as exc:
            status_code = getattr(exc, 'status_code', None)
            return ToolTestResponse(
                tool_id=tool.tool_id,
                success=False,
                status_code=status_code if isinstance(status_code, int) else None,
                duration_ms=_duration_ms(started),
                error=_safe_test_error(exc),
            )

    async def _ensure_name_available(
        self,
        name: str,
        *,
        exclude_id: str | None = None,
    ) -> None:
        existing = await self._tools.aget_by_name(name)
        if existing is not None and existing.tool_id != exclude_id:
            raise ConflictError('tool name already exists', code=40920)


def _validate_parameter_mappings(config: HttpToolConfig) -> None:
    """校验 HTTP 参数映射只引用已声明参数和支持的位置。"""
    names = {parameter.name for parameter in config.parameters}
    for parameter_name, mapping in config.parameter_mapping.items():
        if parameter_name not in names:
            raise ValueError(f'unknown HTTP parameter mapping: {parameter_name}')
        if mapping.get('location') not in {'query', 'path', 'header', 'json'}:
            raise ValueError('unsupported HTTP parameter location')
        if not mapping.get('name'):
            raise ValueError('HTTP parameter mapping name is required')


def validate_http_url(url: str) -> None:
    """校验 HTTP 工具地址的协议和公开地址。"""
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


def _duration_ms(started: float) -> int:
    return max(0, round((monotonic() - started) * 1000))


def _safe_test_error(error: Exception) -> str:
    """仅向管理员返回稳定的错误摘要，不泄露堆栈或配置。"""
    message = str(error)
    return message.split(':', 1)[0][:200] or 'tool test failed'


__all__ = [
    'ToolService',
    '_validate_parameter_mappings',
    'validate_http_url',
]
