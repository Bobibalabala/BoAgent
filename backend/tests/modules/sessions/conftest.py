"""Session 模块测试 fixture。"""

from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine

from boagent.core.infra.database import Base


@pytest_asyncio.fixture
async def async_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """为仓储与端口测试提供内存 SQLite 会话工厂。"""
    engine = create_async_engine('sqlite+aiosqlite:///:memory:')
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()
