"""MCP 模块公开能力。"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.modules.mcp.infrastructure.repo import MCPRepository


@dataclass(frozen=True, slots=True)
class MCPBrief:
    """供其它模块重建 MCP Runtime 的安全配置摘要。"""

    mcp_id: str
    tool_namespace: str
    transport: str
    url: str | None
    command: str | None
    args: tuple[str, ...]
    env: dict[str, str]
    cwd: str | None
    headers: dict[str, str]
    timeout: float
    enabled: bool


class PublicMCPCapability:
    """提供 MCP 配置的跨模块只读查询能力。"""

    @classmethod
    async def aget_brief(cls, session: AsyncSession, mcp_id: str) -> MCPBrief | None:
        """按 ID 返回启用且未删除的安全配置。"""
        record = await MCPRepository(session).aget_by_mcp_id(mcp_id)
        if record is None or record.deleted_at is not None:
            return None
        return MCPBrief(
            mcp_id=record.mcp_id,
            tool_namespace=record.tool_namespace,
            transport=record.transport,
            url=record.url,
            command=record.command,
            args=tuple(record.args or []),
            env=dict(record.env or {}),
            cwd=record.cwd,
            headers=dict(record.headers or {}),
            timeout=record.timeout,
            enabled=bool(record.enabled),
        )


__all__ = ['MCPBrief', 'PublicMCPCapability']
