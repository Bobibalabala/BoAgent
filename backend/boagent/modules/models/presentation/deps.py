"""模型目录 HTTP 依赖。"""

from collections.abc import Callable
from typing import Any

from fastapi import Depends
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import UnitOfWork
from boagent.modules.models.application.service import ModelService
from boagent.modules.users.presentation.deps import require_roles


def get_model_service(request: Request) -> ModelService:
    """从请求级 UoW 装配模型应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('models module requires an AsyncSession')
    return ModelService(session)


def admin_dependency() -> Callable[..., Any]:
    """返回管理员角色依赖。"""
    return require_roles('admin')


admin_only = Depends(admin_dependency())
