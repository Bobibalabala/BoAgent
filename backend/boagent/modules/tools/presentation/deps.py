"""工具模块 HTTP 依赖。"""

from collections.abc import Callable
from typing import Any

from fastapi import Depends
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.tools.application.service import ToolService
from boagent.modules.users.presentation.deps import require_roles


def get_tool_service(request: Request) -> ToolService:
    """从请求级 UoW 装配工具应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('tools module requires an AsyncSession')
    return ToolService(session)


def admin_dependency() -> Callable[..., Any]:
    """返回工具目录管理员角色依赖。"""
    return require_roles('admin')


admin_only = Depends(admin_dependency())
