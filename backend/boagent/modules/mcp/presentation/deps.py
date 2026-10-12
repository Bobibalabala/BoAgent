"""MCP 模块 HTTP 依赖。"""

from collections.abc import Callable
from typing import Any

from fastapi import Depends
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.mcp.application.service import MCPService
from boagent.modules.users.presentation.deps import require_roles


def get_mcp_service(request: Request) -> MCPService:
    """从请求级 UoW 装配 MCP 服务。"""
    uow: UnitOfWork = request.state.uow
    if not isinstance(uow.session, AsyncSession):
        raise RuntimeError('mcp module requires an AsyncSession')
    return MCPService(uow.session)


def admin_dependency() -> Callable[..., Any]:
    """返回管理员角色依赖。"""
    return require_roles('admin')


admin_only = Depends(admin_dependency())
