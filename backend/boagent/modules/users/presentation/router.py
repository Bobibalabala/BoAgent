"""用户账号 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from boagent.core.http.deps import get_current_user_id
from boagent.core.http.responses import ok
from boagent.modules.users.application.service import UserService
from boagent.modules.users.presentation.deps import get_current_user
from boagent.modules.users.presentation.deps import get_user_service
from boagent.modules.users.presentation.schemas import LoginRequest
from boagent.modules.users.presentation.schemas import LoginResponse
from boagent.modules.users.presentation.schemas import PublicUser
from boagent.modules.users.presentation.schemas import RegisterRequest

router = APIRouter(prefix='/api/v1/users', tags=['users'])


@router.post('/register')
async def register(
    request: Request,
    data: RegisterRequest,
    service: UserService = Depends(get_user_service),
):
    user = await service.aregister(
        data.username,
        data.password,
        data.email,
        data.nickname,
    )
    return ok(
        request,
        {'user': PublicUser.model_validate(user).model_dump()},
    )


@router.post('/login', response_model=None)
async def login(
    request: Request,
    data: LoginRequest,
    service: UserService = Depends(get_user_service),
):
    token, user = await service.alogin(data.username, data.password)
    payload = LoginResponse(
        access_token=token,
        user=PublicUser.model_validate(user),
    )
    return ok(request, payload.model_dump())


@router.get('/me')
async def get_me(
    request: Request,
    user=Depends(get_current_user),
):
    return ok(
        request,
        PublicUser.model_validate(user).model_dump(),
    )
