"""工具目录公开只读端口。"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.modules.tools.infrastructure.repo import ToolRepository


@dataclass(frozen=True, slots=True)
class ToolBrief:
    """供其它模块使用的工具只读摘要。"""

    tool_id: str
    tool_type: str
    name: str
    description: str
    input_schema: dict[str, Any]
    config: dict[str, Any]
    enabled: bool
    implementation_available: bool
    version: int


class PublicToolsCapability:
    """提供工具目录的跨模块只读查询能力。"""

    @classmethod
    async def alist_by_ids(
        cls,
        session: AsyncSession,
        tool_ids: list[str],
    ) -> list[ToolBrief]:
        """按 ID 批量返回工具摘要。"""
        records = await ToolRepository(session).alist_by_tool_ids(tool_ids)
        return [_to_brief(record) for record in records]

    @classmethod
    async def aget_brief(
        cls,
        session: AsyncSession,
        tool_id: str,
    ) -> ToolBrief | None:
        """按 ID 返回工具摘要。"""
        record = await ToolRepository(session).aget_by_tool_id(tool_id)
        return _to_brief(record) if record is not None else None


def _to_brief(record: Any) -> ToolBrief:
    """将工具 ORM 转换为只读摘要。"""
    return ToolBrief(
        tool_id=record.tool_id,
        tool_type=record.tool_type,
        name=record.name,
        description=record.description,
        input_schema=dict(record.input_schema or {}),
        config=dict(record.config or {}),
        enabled=bool(record.enabled),
        implementation_available=bool(record.implementation_available),
        version=record.version,
    )


__all__ = [
    'PublicToolsCapability',
    'ToolBrief',
]
