"""同步代码内置工具到数据库目录。"""

import json

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.builtin_tools.registry import BuiltinToolClass
from boagent.builtin_tools.registry import initialize_builtin_registry
from boagent.core.common.clock import now_ms
from boagent.modules.tools.infrastructure.orm import ToolORM
from boagent.modules.tools.infrastructure.repo import ToolRepository


class BuiltinToolSynchronizer:
    """校验内置工具并增量同步其目录元数据。"""

    def __init__(self, session: AsyncSession) -> None:
        self._tools = ToolRepository(session)

    async def async_sync(self) -> dict[str, BuiltinToolClass]:
        """同步内置工具并返回新的内存注册表。"""
        registry = initialize_builtin_registry()
        records = await self._tools.alist_active()
        records_by_id = {record.tool_id: record for record in records}
        now = now_ms()
        registered_ids: set[str] = set()
        for tool_id, tool_class in registry.items():
            tool = tool_class()
            schema = _normalized(tool.args_schema.model_json_schema())
            record = records_by_id.get(tool_id)
            if record is None:
                record = ToolORM(
                    tool_id=tool_id,
                    tool_type='builtin',
                    name=tool.name,
                    description=tool.description,
                    input_schema=schema,
                    config={},
                    enabled=1,
                    implementation_available=1,
                    version=1,
                    created_by=None,
                    created_at=now,
                    updated_at=now,
                )
                await self._tools.asave(record)
            else:
                _update_builtin_record(record, tool.name, tool.description, schema, now)
            registered_ids.add(tool_id)
        for record in records:
            if record.tool_type == 'builtin' and record.tool_id not in registered_ids:
                record.implementation_available = 0
                record.enabled = 0
                record.updated_at = now
        return registry


def _update_builtin_record(
    record: ToolORM,
    name: str,
    description: str,
    input_schema: dict[str, object],
    timestamp: int,
) -> None:
    """只更新发生变化的内置元数据字段。"""
    changed = False
    if record.tool_type != 'builtin':
        raise ValueError(f'tool type conflict for builtin tool: {record.tool_id}')
    if record.name != name:
        record.name = name
        changed = True
    if record.description != description:
        record.description = description
        changed = True
    if _normalized(record.input_schema) != input_schema:
        record.input_schema = input_schema
        changed = True
    if not record.implementation_available:
        record.implementation_available = 1
        changed = True
    if changed:
        record.version += 1
        record.updated_at = timestamp


def _normalized(value: object) -> dict[str, object]:
    """使用稳定键顺序规范化 JSON 对象。"""
    if not isinstance(value, dict):
        return {}
    return json.loads(json.dumps(value, sort_keys=True, ensure_ascii=False))


__all__ = ['BuiltinToolSynchronizer']
