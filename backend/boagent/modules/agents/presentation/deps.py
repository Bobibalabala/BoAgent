"""Agent HTTP 依赖。"""

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.agents.application.service import AgentService


def get_agent_service(request: Request) -> AgentService:
    """从请求级 UoW 装配 Agent 应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('agents module requires an AsyncSession')
    return AgentService(session)
