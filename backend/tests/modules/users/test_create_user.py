"""Test the local user creation command."""

from unittest.mock import patch

import pytest
from sqlalchemy import select
import pytest_asyncio

from boagent.core.http.exceptions import ConflictError
from boagent.core.infra.database import Base
from boagent.core.infra.database import DatabaseManager
from boagent.modules.users.infrastructure.orm import UserORM
from scripts.create_user import _read_password
from scripts.create_user import create_user as run_create_user


@pytest_asyncio.fixture
async def initialized_db(db_manager: DatabaseManager):
    await db_manager.astartup()
    async with db_manager.aget_engine().begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield db_manager
    await db_manager.ashutdown()


async def create_user(
    username: str,
    password: str,
    is_admin: bool,
) -> str:
    return await run_create_user(
        username,
        password,
        None,
        None,
        is_admin,
    )


@pytest.mark.asyncio
async def test_create_user_defaults_to_user_role(initialized_db: DatabaseManager) -> None:
    username = await create_user(' Alice ', 'secure-password', False)
    async with initialized_db.acreate_session() as session:
        user = await session.scalar(select(UserORM).where(UserORM.username == username))
    assert user is not None
    assert user.role == 'user'
    assert user.status == 1


@pytest.mark.asyncio
async def test_create_user_can_assign_admin_role(initialized_db: DatabaseManager) -> None:
    username = await create_user('admin', 'secure-password', True)
    async with initialized_db.acreate_session() as session:
        user = await session.scalar(select(UserORM).where(UserORM.username == username))
    assert user is not None
    assert user.role == 'admin'


@pytest.mark.asyncio
async def test_duplicate_user_creation_does_not_promote_existing_account(
    initialized_db: DatabaseManager,
) -> None:
    await create_user('duplicate', 'secure-password', False)
    with pytest.raises(ConflictError):
        await create_user('duplicate', 'another-password', True)
    async with initialized_db.acreate_session() as session:
        users = list((await session.scalars(
            select(UserORM).where(UserORM.username == 'duplicate')
        )).all())
    assert len(users) == 1
    assert users[0].role == 'user'


def test_password_prompt_confirms_without_exposing_value() -> None:
    with patch('scripts.create_user.getpass', side_effect=['secret-value', 'secret-value']) as prompt:
        assert _read_password() == 'secret-value'
        assert prompt.call_count == 2


def test_password_prompt_rejects_mismatch() -> None:
    with patch('scripts.create_user.getpass', side_effect=['first', 'second']):
        with pytest.raises(ValueError, match='Passwords do not match'):
            _read_password()


def test_password_prompt_rejects_more_than_72_bytes() -> None:
    password = 'a' * 73
    with patch('scripts.create_user.getpass', side_effect=[password, password]):
        with pytest.raises(ValueError, match='72 UTF-8 bytes'):
            _read_password()
