"""用户模块 HTTP 依赖。"""

from collections.abc import Callable
from typing import Any

from fastapi import Depends
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.http.deps import get_current_user_id
from boagent.core.http.exceptions import ForbiddenError
from boagent.core.infra.database import UnitOfWork
from boagent.modules.users.application.service import UserService


def get_user_service(
    request: Request,
) -> UserService:
    """从请求级 UoW 装配用户应用服务。"""
    uow: UnitOfWork = request.state.uow
    session = uow.session
    if not isinstance(session, AsyncSession):
        raise RuntimeError('users module requires an AsyncSession')
    return UserService(session)


async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    service: UserService = Depends(get_user_service),
) -> Any:
    """解析 token 并加载有效账号。"""
    return await service.aget_current_user(user_id)


def require_roles(
    *roles: str,
) -> Callable[..., Any]:
    """创建按当前数据库角色授权的依赖。"""
    allowed_roles = frozenset(roles)

    async def role_guard(
        user: Any = Depends(get_current_user),
    ) -> Any:
        if user.role not in allowed_roles:
            raise ForbiddenError()
        return user

    return role_guard
