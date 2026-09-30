"""测试用户仓储持久化行为。"""

import pytest
from sqlalchemy.exc import IntegrityError

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.modules.users.infrastructure.orm import UserORM
from boagent.modules.users.infrastructure.repo import UserRepository


@pytest.mark.asyncio
async def test_repository_saves_user_with_nullable_email(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        repository = UserRepository(session)
        timestamp = now_ms()
        user = UserORM(
            user_id=new_id('user'),
            username='alice',
            email=None,
            password_hash='hash',
            nickname='alice',
            role='user',
            status=1,
            created_at=timestamp,
            updated_at=timestamp,
        )
        await repository.asave(user)
        await session.commit()
        loaded = await repository.aget_by_username('alice')

    assert loaded is not None
    assert loaded.email is None
    assert loaded.user_id.startswith('user.')


@pytest.mark.asyncio
async def test_database_unique_constraints_reject_duplicate_username(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        repository = UserRepository(session)
        timestamp = now_ms()
        await repository.asave(
            UserORM(
                user_id=new_id('user'),
                username='alice',
                email=None,
                password_hash='hash',
                nickname='alice',
                role='user',
                status=1,
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
        await session.commit()

        with pytest.raises(IntegrityError):
            await UserRepository(session).asave(
                UserORM(
                    user_id=new_id('user'),
                    username='alice',
                    email=None,
                    password_hash='hash',
                    nickname='alice',
                    role='user',
                    status=1,
                    created_at=timestamp,
                    updated_at=timestamp,
                )
            )
