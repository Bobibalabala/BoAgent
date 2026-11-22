"""Session 列表筛选与聚合测试。"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.http.exceptions import NotFoundError
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.public import PublicAgentsCapability
from boagent.modules.sessions.application.service import SessionService
from boagent.modules.sessions.application.service import _query_title
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM


@pytest.mark.parametrize(
    ('query', 'expected'),
    [
        ({'blocks': [{'type': 'text', 'text': '请分析这个文件'}]}, '请分析这个文件'),
        ({'blocks': [{'type': 'file', 'name': 'report.pdf'}]}, 'report.pdf'),
        (
            {'blocks': [
                {'type': 'text', 'text': '请分析'},
                {'type': 'file', 'name': 'report.pdf'},
            ]},
            '请分析',
        ),
    ],
)
def test_query_title_uses_message_text_or_attachment_name(
    query: dict[str, object],
    expected: str,
) -> None:
    assert _query_title(query) == expected
@pytest.mark.asyncio
async def test_soft_delete_session_keeps_attachment_snapshots_unchanged(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        chat_session = _session('session.keep-files', 'owner.a', 'agent.a', 1, 1)
        session.add(_agent('agent.a', 'owner.a', 'Agent A'))
        session.add(chat_session)
        attachment_snapshot = {
            'file_id': 'file.keep',
            'object_key': 'sessions/session.keep-files/attachments/file.keep',
        }
        session.add(TurnORM(
            turn_id='turn.keep-files',
            session_id=chat_session.session_id,
            agent_id=chat_session.agent_id,
            agent_version_id='version.a',
            turn_index=1,
            status='completed',
            query={'blocks': [{'type': 'file', 'file_id': 'file.keep'}]},
            attachments=[attachment_snapshot],
            started_at=1,
            created_at=1,
        ))
        await session.flush()

        await SessionService(session).adelete_session(
            chat_session.session_id,
            owner_id='owner.a',
        )
        await session.flush()
        await session.refresh(chat_session)
        turn = await session.get(TurnORM, 'turn.keep-files')

    assert chat_session.deleted_at is not None
    assert turn is not None and turn.attachments == [attachment_snapshot]


@pytest.mark.asyncio
async def test_agent_name_capability_returns_only_requested_live_agents(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _agent('agent.a', 'owner.a', 'Agent A'),
                _agent('agent.b', 'owner.b', 'Agent B'),
            ]
        )
        await session.commit()

        names = await PublicAgentsCapability.alist_names(session, ['agent.a'])

    assert names == {'agent.a': 'Agent A'}


@pytest.mark.asyncio
async def test_list_sessions_filters_owner_agent_and_creation_range(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _agent('agent.a', 'owner.a', 'Agent A'),
                _agent('agent.b', 'owner.b', 'Agent B'),
            ]
        )
        session.add_all(
            [
                _session('session.new', 'owner.a', 'agent.a', 200, 300),
                _session('session.old', 'owner.a', 'agent.a', 100, 100),
                _session('session.other', 'owner.b', 'agent.b', 250, 400),
            ]
        )
        session.add(_turn('turn.new', 'session.new', 1))
        await session.commit()

        items, total = await SessionService(session).alist_sessions(
            owner_id='owner.a',
            agent_id='agent.a',
            created_from=200,
            created_to=200,
            page=1,
            page_size=20,
        )

    assert total == 1
    assert len(items) == 1
    assert items[0].session.session_id == 'session.new'
    assert items[0].agent_name == 'Agent A'
    assert items[0].turn_count == 1


@pytest.mark.asyncio
async def test_list_sessions_excludes_sessions_for_deleted_agents(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        deleted_agent = _agent('agent.deleted', 'owner.a', 'Deleted Agent')
        deleted_agent.deleted_at = 500
        session.add_all(
            [
                _agent('agent.live', 'owner.a', 'Live Agent'),
                deleted_agent,
                _session('session.live', 'owner.a', 'agent.live', 100, 200),
                _session('session.deleted-agent', 'owner.a', 'agent.deleted', 200, 300),
            ]
        )
        await session.commit()

        items, total = await SessionService(session).alist_sessions(
            owner_id='owner.a',
            agent_id=None,
            created_from=None,
            created_to=None,
            page=1,
            page_size=20,
        )

    assert total == 1
    assert [item.session.session_id for item in items] == ['session.live']
    assert items[0].agent_name == 'Live Agent'


@pytest.mark.asyncio
async def test_get_session_hides_history_when_agent_is_deleted(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        deleted_agent = _agent('agent.deleted', 'owner.a', 'Deleted Agent')
        deleted_agent.deleted_at = 500
        session.add(deleted_agent)
        session.add(_session('session.deleted-agent', 'owner.a', 'agent.deleted', 200, 300))
        await session.commit()

        with pytest.raises(NotFoundError, match='session not found'):
            await SessionService(session).aget_session(
                'session.deleted-agent',
                owner_id='owner.a',
            )


@pytest.mark.asyncio
async def test_list_sessions_orders_by_activity_and_returns_empty_counts(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(_agent('agent.a', 'owner.a', 'Agent A'))
        session.add_all(
            [
                _session('session.first', 'owner.a', 'agent.a', 10, 300),
                _session('session.second', 'owner.a', 'agent.a', 20, 400),
            ]
        )
        await session.commit()

        items, total = await SessionService(session).alist_sessions(
            owner_id='owner.a',
            agent_id=None,
            created_from=None,
            created_to=None,
            page=1,
            page_size=20,
        )

    assert total == 2
    assert [item.session.session_id for item in items] == ['session.second', 'session.first']
    assert [item.turn_count for item in items] == [0, 0]


def _agent(agent_id: str, owner_id: str, name: str) -> AgentORM:
    return AgentORM(
        agent_id=agent_id,
        owner_id=owner_id,
        name=name,
        status='published',
        enabled=1,
        agent_type='react',
        model_config={},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
    )


def _session(
    session_id: str,
    owner_id: str,
    agent_id: str,
    created_at: int,
    updated_at: int,
) -> SessionORM:
    return SessionORM(
        session_id=session_id,
        owner_id=owner_id,
        agent_id=agent_id,
        title=session_id,
        created_at=created_at,
        updated_at=updated_at,
    )


def _turn(turn_id: str, session_id: str, turn_index: int) -> TurnORM:
    return TurnORM(
        turn_id=turn_id,
        session_id=session_id,
        agent_id='agent.a',
        agent_version_id='version.a',
        turn_index=turn_index,
        status='completed',
        query={'blocks': []},
        started_at=1,
        created_at=1,
    )
