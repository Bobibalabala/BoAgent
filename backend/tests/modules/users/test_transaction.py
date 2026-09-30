"""用真实数据库校验请求级事务的提交与回滚。

内存 SQLite 在每次新建连接时都会重建，读不到别的连接写的数据，所以这里用
临时文件库，再用标准库 sqlite3 从事件循环外读回，验证中间件真的提交/回滚了。
"""

from collections.abc import Iterator
from contextlib import asynccontextmanager
from pathlib import Path
import sqlite3

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request
import pytest

from boagent.core.config.settings import settings
from boagent.core.http.handlers import register_exception_handlers
from boagent.core.infra.database import Base
from boagent.core.infra.database import DatabaseManager
from boagent.core.middleware.session import SessionMiddleware
from boagent.modules.users.application.service import UserService
from boagent.modules.users.presentation.deps import get_user_service
from boagent.modules.users.presentation.router import router

_TEST_JWT_SECRET = 'test-secret-key-at-least-32-bytes-long'
_REGISTER = {'username': 'alice', 'password': 'secure-password'}


@pytest.fixture
def database_file(tmp_path: Path) -> Path:
    return tmp_path / 'users-transaction.db'


@pytest.fixture
def db_manager(
    database_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[DatabaseManager]:
    monkeypatch.setattr(settings, 'jwt_secret', _TEST_JWT_SECRET)
    db = DatabaseManager(database_url=f'sqlite:///{database_file}')
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    yield db


@pytest.fixture
def client(db_manager: DatabaseManager) -> Iterator[TestClient]:
    app = FastAPI()
    app.add_middleware(SessionMiddleware)
    register_exception_handlers(app)
    app.include_router(router)

    def provide_service(request: Request) -> UserService:
        return UserService(request.state.uow.session)

    app.dependency_overrides[get_user_service] = provide_service

    @asynccontextmanager
    async def test_lifespan(test_app: FastAPI):
        await db_manager.astartup()
        try:
            async with db_manager.aget_engine().begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            yield
        finally:
            await db_manager.ashutdown()

    app.router.lifespan_context = test_lifespan
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def _usernames(database_file: Path) -> list[str]:
    """从事件循环外用标准库读回持久化结果。"""
    connection = sqlite3.connect(database_file)
    try:
        rows = connection.execute('SELECT username FROM boagent_users').fetchall()
        return [row[0] for row in rows]
    finally:
        connection.close()


def test_successful_register_is_committed(
    client: TestClient,
    database_file: Path,
) -> None:
    assert client.post('/api/v1/users/register', json=_REGISTER).status_code == 200

    assert _usernames(database_file) == ['alice']


def test_conflicting_register_rolls_back(
    client: TestClient,
    database_file: Path,
) -> None:
    assert client.post('/api/v1/users/register', json=_REGISTER).status_code == 200
    assert client.post('/api/v1/users/register', json=_REGISTER).status_code == 409

    assert _usernames(database_file) == ['alice']


def test_validation_failure_writes_nothing(
    client: TestClient,
    database_file: Path,
) -> None:
    response = client.post(
        '/api/v1/users/register',
        json={'username': 'alice', 'password': ''},
    )

    assert response.status_code == 422
    assert _usernames(database_file) == []


def test_unauthenticated_request_writes_nothing(
    client: TestClient,
    database_file: Path,
) -> None:
    assert client.get('/api/v1/users/me').status_code == 401

    assert _usernames(database_file) == []
