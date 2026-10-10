"""工具模块 HTTP 依赖。"""

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.tools.application.service import ToolService


def get_tool_service(request: Request) -> ToolService:
    """从请求级 UoW 装配工具应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('tools module requires an AsyncSession')
    return ToolService(session)
