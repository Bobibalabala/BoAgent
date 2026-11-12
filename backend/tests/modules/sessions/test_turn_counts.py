"""Turn 聚合查询与 sessions 端口测试。"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.sessions.infrastructure.repo import TurnRepository
from boagent.modules.sessions.public import PublicSessionsCapability


@pytest.mark.asyncio
async def test_count_all_without_scope_counts_every_turn(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all([_turn('turn.1', 'agent.a'), _turn('turn.2', 'agent.b')])
        await session.commit()

        total = await PublicSessionsCapability.count_turns(session)

    assert total == 2


@pytest.mark.asyncio
async def test_count_all_respects_agent_scope(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _turn('turn.1', 'agent.a'),
                _turn('turn.2', 'agent.a'),
                _turn('turn.3', 'agent.b'),
            ]
        )
        await session.commit()

        total = await PublicSessionsCapability.count_turns(session, agent_ids=['agent.a'])

    assert total == 2


@pytest.mark.asyncio
async def test_count_all_returns_zero_for_empty_scope(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(_turn('turn.1', 'agent.a'))
        await session.commit()

        total = await PublicSessionsCapability.count_turns(session, agent_ids=[])

    assert total == 0


@pytest.mark.asyncio
async def test_count_by_agent_groups_counts(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _turn('turn.1', 'agent.a'),
                _turn('turn.2', 'agent.a'),
                _turn('turn.3', 'agent.b'),
            ]
        )
        await session.commit()

        counts = await PublicSessionsCapability.count_turns_by_agent(
            session,
            agent_ids=['agent.a', 'agent.b', 'agent.c'],
        )

    assert counts == {'agent.a': 2, 'agent.b': 1}


@pytest.mark.asyncio
async def test_count_by_agent_omits_agents_without_turns(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(_turn('turn.1', 'agent.a'))
        await session.commit()

        counts = await PublicSessionsCapability.count_turns_by_agent(
            session,
            agent_ids=['agent.a', 'agent.empty'],
        )

    assert counts.get('agent.empty', 0) == 0


@pytest.mark.asyncio
async def test_count_by_agent_returns_empty_for_empty_scope(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(_turn('turn.1', 'agent.a'))
        await session.commit()

        counts = await PublicSessionsCapability.count_turns_by_agent(session, agent_ids=[])

    assert counts == {}


@pytest.mark.asyncio
async def test_repository_counts_only_persisted_turns(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """没有任何 Turn 行时返回 0，而不是拿别的表凑数。"""
    async with async_session_factory() as session:
        total = await TurnRepository(session).acount_all()
        counts = await TurnRepository(session).acount_by_agent(['agent.a'])

    assert total == 0
    assert counts == {}


def _turn(turn_id: str, agent_id: str) -> TurnORM:
    """每条 Turn 默认独立 Session，避免撞上 ``(session_id, turn_index)`` 唯一约束。"""
    return TurnORM(
        turn_id=turn_id,
        session_id=f'session.{turn_id}',
        agent_id=agent_id,
        agent_version_id='version.1',
        turn_index=1,
        status='completed',
        query={'blocks': []},
        started_at=1,
        created_at=1,
    )
