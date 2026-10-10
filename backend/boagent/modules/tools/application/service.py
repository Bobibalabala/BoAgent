"""工具目录应用服务。"""

from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.aicore.tool.http_models import build_input_model
from boagent.core.aicore.tool.http_models import validate_input_schema
from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.modules.tools.domain.errors import ToolConflictError
from boagent.modules.tools.infrastructure.orm import ToolORM
from boagent.modules.tools.infrastructure.repo import ToolRepository
from boagent.modules.tools.presentation.schemas import HttpToolConfig

_TOOL_NOT_FOUND = 40420


class ToolService:
    """编排工具目录和自定义 HTTP 工具用例。"""

    def __init__(self, session: AsyncSession) -> None:
        self._tools = ToolRepository(session)

    async def alist(self) -> list[ToolORM]:
        """查询可见工具目录。"""
        return await self._tools.alist_active()

    async def aget(self, tool_id: str) -> ToolORM:
        """按 ID 获取未删除工具。"""
        tool = await self._tools.aget_by_tool_id(tool_id)
        if tool is None or tool.deleted_at is not None:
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
            'parameters': [parameter.model_dump(mode='json') for parameter in config.parameters],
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


    """校验 HTTP 工具地址的协议和公开地址。"""
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise ValueError('tool URL must use http or https')
    if parsed.username or parsed.password or parsed.fragment:
        raise ValueError('tool URL cannot contain credentials or fragment')


__all__ = [
    'ToolService',
    '_validate_parameter_mappings',
    'validate_http_url',
]
