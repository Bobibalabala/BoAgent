"""测试用户注册、登录及当前用户行为。"""

import pytest

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import ForbiddenError
from boagent.core.http.exceptions import UnauthorizedError
from boagent.core.security.password import verify_password
from boagent.modules.users.application.service import UserService


@pytest.mark.asyncio
async def test_register_normalizes_identifiers_and_applies_defaults(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        user = await UserService(session).aregister(
            ' Alice ',
            'secure-password',
            ' ALICE@example.com ',
            None,
        )

    assert user.username == 'alice'
    assert user.email == 'alice@example.com'
    assert user.nickname == 'alice'
    assert user.role == 'user'
    assert user.status == 1
    assert verify_password('secure-password', user.password_hash)


@pytest.mark.asyncio
async def test_register_rejects_duplicate_normalized_username(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        await service.aregister('Alice', 'secure-password', None, None)
        await session.commit()
        with pytest.raises(ConflictError):
            await service.aregister(' alice ', 'another-password', None, None)


@pytest.mark.asyncio
async def test_login_issues_access_token_for_enabled_user(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        await service.aregister('Alice', 'secure-password', None, None)
        await session.commit()
        token, user = await service.alogin(' ALICE ', 'secure-password')

    assert token
    assert user.username == 'alice'


@pytest.mark.asyncio
async def test_login_hides_missing_user_and_wrong_password(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        await service.aregister('alice', 'secure-password', None, None)
        await session.commit()
        with pytest.raises(UnauthorizedError) as wrong_password:
            await service.alogin('alice', 'wrong-password')
        with pytest.raises(UnauthorizedError) as missing_user:
            await service.alogin('missing', 'wrong-password')

    assert str(wrong_password.value) == str(missing_user.value)


@pytest.mark.asyncio
async def test_login_rejects_disabled_and_deleted_accounts(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        disabled = await service.aregister('disabled', 'secure-password', None, None)
        disabled.status = 0
        deleted = await service.aregister('deleted', 'secure-password', None, None)
        deleted.deleted_at = now_ms()
        await session.commit()
        with pytest.raises(UnauthorizedError):
            await service.alogin('disabled', 'secure-password')
        with pytest.raises(UnauthorizedError):
            await service.alogin('deleted', 'secure-password')


@pytest.mark.asyncio
async def test_register_rejects_duplicate_normalized_email(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        await service.aregister('alice', 'secure-password', 'alice@example.com', None)
        await session.commit()
        with pytest.raises(ConflictError):
            await service.aregister('bob', 'secure-password', ' ALICE@example.com ', None)


@pytest.mark.asyncio
async def test_register_keeps_explicit_nickname(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        user = await UserService(session).aregister(
            'alice',
            'secure-password',
            None,
            '  Alice  ',
        )

    assert user.nickname == 'Alice'


@pytest.mark.asyncio
async def test_register_falls_back_to_username_for_blank_nickname(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        user = await UserService(session).aregister(
            'alice',
            'secure-password',
            None,
            '   ',
        )

    assert user.nickname == 'alice'


@pytest.mark.asyncio
async def test_current_user_distinguishes_missing_from_disabled(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        user = await service.aregister('alice', 'secure-password', None, None)
        await session.commit()
        assert (await service.aget_current_user(user.user_id)).user_id == user.user_id
        user.status = 0
        await session.commit()
        with pytest.raises(ForbiddenError):
            await service.aget_current_user(user.user_id)
        with pytest.raises(UnauthorizedError):
            await service.aget_current_user(new_id('user'))


@pytest.mark.asyncio
async def test_current_user_rejects_soft_deleted_account(
    async_session_factory,
) -> None:
    async with async_session_factory() as session:
        service = UserService(session)
        user = await service.aregister('alice', 'secure-password', None, None)
        await session.commit()
        user.deleted_at = now_ms()
        await session.commit()
        with pytest.raises(ForbiddenError):
            await service.aget_current_user(user.user_id)
