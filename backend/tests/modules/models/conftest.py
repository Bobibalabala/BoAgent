"""模型模块测试 fixture。"""

from collections.abc import AsyncIterator
from collections.abc import Iterator
from contextlib import asynccontextmanager

from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine
from starlette.requests import Request

from boagent.core.config.settings import settings
from boagent.core.http.handlers import register_exception_handlers
from boagent.core.infra.database import Base
from boagent.core.infra.database import DatabaseManager
from boagent.core.middleware.session import SessionMiddleware
from boagent.modules.models.application.service import ModelService
from boagent.modules.models.presentation.deps import get_model_service
from boagent.modules.models.presentation.router import router
from boagent.modules.users.infrastructure.orm import UserORM


@pytest.fixture(autouse=True)
def model_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """为模型和认证测试设置稳定密钥。"""
    monkeypatch.setattr(settings, 'crypto_key', Fernet.generate_key().decode())
    monkeypatch.setattr(settings, 'jwt_secret', 'test-secret-key-at-least-32-bytes-long')
    monkeypatch.setattr(settings, 'http_total_timeout', 1.0)


@pytest_asyncio.fixture
async def async_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def db_manager(monkeypatch: pytest.MonkeyPatch) -> Iterator[DatabaseManager]:
    """将进程级数据库单例指向内存 SQLite。"""
    db = DatabaseManager(database_url='sqlite:///:memory:')
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    yield db


@pytest.fixture
def client(
    db_manager: DatabaseManager,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    app = FastAPI()
    app.add_middleware(SessionMiddleware)
    register_exception_handlers(app)
    app.include_router(router)

    def provide_service(request: Request) -> ModelService:
        return ModelService(request.state.uow.session)

    app.dependency_overrides[get_model_service] = provide_service

    @asynccontextmanager
    async def test_lifespan(_app: FastAPI):
        await db_manager.astartup()
        try:
            async with db_manager.aget_engine().begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            async with db_manager.acreate_session() as session:
                session.add_all(
                    [
                        UserORM(
                            user_id='user.admin',
                            username='admin',
                            email=None,
                            password_hash='unused',
                            nickname='Admin',
                            role='admin',
                            status=1,
                            created_at=1,
                            updated_at=1,
                        ),
                        UserORM(
                            user_id='user.normal',
                            username='normal',
                            email=None,
                            password_hash='unused',
                            nickname='Normal',
                            role='user',
                            status=1,
                            created_at=1,
                            updated_at=1,
                        ),
                    ]
                )
                await session.commit()
            yield
        finally:
            await db_manager.ashutdown()

    app.router.lifespan_context = test_lifespan
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
