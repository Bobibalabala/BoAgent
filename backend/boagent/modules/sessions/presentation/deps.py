"""Session HTTP 依赖。"""

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.sessions.application.service import SessionService


def get_session_service(request: Request) -> SessionService:
    """从请求级 UoW 装配 Session 应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('sessions module requires an AsyncSession')
    return SessionService(session)
