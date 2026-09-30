"""用户模块测试 fixture。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from contextlib import asynccontextmanager

from fastapi import Depends
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine
import pytest
import pytest_asyncio

from boagent.core.config.settings import settings
from boagent.core.http.handlers import register_exception_handlers
from boagent.core.infra.database import Base
from boagent.core.infra.database import DatabaseManager
from boagent.core.middleware.session import SessionMiddleware
from boagent.modules.users.application.service import UserService
from boagent.modules.users.presentation.deps import get_user_service
from boagent.modules.users.presentation.deps import require_roles
from boagent.modules.users.presentation.router import router

_TEST_JWT_SECRET = 'test-secret-key-at-least-32-bytes-long'


@pytest_asyncio.fixture
async def async_session_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    monkeypatch.setattr(settings, 'jwt_secret', _TEST_JWT_SECRET)
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def db_manager(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[DatabaseManager]:
    """进程级 DatabaseManager 单例，指向共享的内存 SQLite。"""
    monkeypatch.setattr(settings, 'jwt_secret', _TEST_JWT_SECRET)
    db = DatabaseManager(database_url='sqlite:///:memory:')
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    yield db


@pytest.fixture
def client(
    db_manager: DatabaseManager,
) -> Iterator[TestClient]:
    app = FastAPI()
    app.add_middleware(SessionMiddleware)
    register_exception_handlers(app)
    app.include_router(router)

    def provide_service(request: Request) -> UserService:
        return UserService(request.state.uow.session)

    app.dependency_overrides[get_user_service] = provide_service

    @app.get('/_test/admin')
    async def admin_only(user=Depends(require_roles('admin'))):
        return {'user_id': user.user_id}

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
    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client
