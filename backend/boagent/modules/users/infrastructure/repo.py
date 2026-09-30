"""用户模块数据访问层。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.infra.database import BaseRepository
from boagent.modules.users.infrastructure.orm import UserORM


class UserRepository(BaseRepository[UserORM]):
    """封装 users 单表异步查询。"""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(session, UserORM)

    async def aget_by_user_id(
        self,
        user_id: str,
    ) -> UserORM | None:
        return await self.session.get(UserORM, user_id)

    async def aget_by_username(
        self,
        username: str,
    ) -> UserORM | None:
        result = await self.session.execute(
            select(UserORM).where(UserORM.username == username)
        )
        return result.scalar_one_or_none()

    async def aget_by_email(
        self,
        email: str,
    ) -> UserORM | None:
        result = await self.session.execute(
            select(UserORM).where(UserORM.email == email)
        )
        return result.scalar_one_or_none()
