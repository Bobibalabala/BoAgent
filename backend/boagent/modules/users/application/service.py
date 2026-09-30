"""用户模块应用服务。"""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import ForbiddenError
from boagent.core.http.exceptions import UnauthorizedError
from boagent.core.security.jwt import create_access_token
from boagent.core.security.password import hash_password
from boagent.core.security.password import verify_password
from boagent.modules.users.infrastructure.orm import UserORM
from boagent.modules.users.infrastructure.repo import UserRepository


class UserService:
    """编排用户注册、登录与当前账号查询。"""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self._session = session
        self._users = UserRepository(session)

    async def aregister(
        self,
        username: str,
        password: str,
        email: str | None,
        nickname: str | None,
    ) -> UserORM:
        normalized_username = _normalize(username)
        normalized_email = _normalize(email) if email else None
        if await self._users.aget_by_username(normalized_username):
            raise ConflictError('username already exists')
        if normalized_email and await self._users.aget_by_email(normalized_email):
            raise ConflictError('email already exists')

        timestamp = now_ms()
        user = UserORM(
            user_id=new_id('user'),
            username=normalized_username,
            email=normalized_email,
            password_hash=hash_password(password),
            nickname=(nickname.strip() if nickname and nickname.strip() else normalized_username),
            role='user',
            status=1,
            created_at=timestamp,
            updated_at=timestamp,
        )
        try:
            return await self._users.asave(user)
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError('account identifier already exists') from exc

    async def alogin(
        self,
        username: str,
        password: str,
    ) -> tuple[str, UserORM]:
        normalized_username = _normalize(username)
        user = await self._users.aget_by_username(normalized_username)
        if user is None or user.deleted_at is not None or user.status != 1:
            raise UnauthorizedError('username or password is incorrect')
        if not verify_password(password, user.password_hash):
            raise UnauthorizedError('username or password is incorrect')
        return create_access_token(user.user_id), user

    async def aget_current_user(
        self,
        user_id: str,
    ) -> UserORM:
        user = await self._users.aget_by_user_id(user_id)
        if user is None:
            raise UnauthorizedError()
        if user.deleted_at is not None or user.status != 1:
            raise ForbiddenError()
        return user


def _normalize(value: str) -> str:
    return value.strip().lower()
