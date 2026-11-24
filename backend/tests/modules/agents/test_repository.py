"""Agent 仓储查询测试。"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.repo import AgentRepository


@pytest.mark.asyncio
async def test_list_page_filters_scope_status_and_search(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _agent('agent.a', 'user.one', 'Alpha', 'first'),
                _agent('agent.b', 'user.one', 'Beta', 'target'),
                _agent('agent.c', 'user.two', 'Target', None),
                _agent('agent.d', 'user.one', 'Archived', 'target', status='archived'),
                _agent('agent.e', 'user.one', 'Deleted', 'target', deleted_at=10),
            ]
        )
        await session.commit()

        agents, total = await AgentRepository(session).alist_page(
            owner_id='user.one',
            keyword='TARGET',
            page=1,
            page_size=20,
        )

    assert total == 1
    assert [agent.agent_id for agent in agents] == ['agent.b']


@pytest.mark.asyncio
async def test_list_runtime_agents_excludes_archived_and_deleted(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _agent('agent.draft', 'user.one', 'Draft', None),
                _agent('agent.archived', 'user.one', 'Archived', None, status='archived'),
                _agent('agent.deleted', 'user.one', 'Deleted', None, deleted_at=10),
            ]
        )
        await session.commit()

        agents = await AgentRepository(session).alist_runtime_agents()

    assert [agent.agent_id for agent in agents] == ['agent.draft']


@pytest.mark.asyncio
async def test_list_page_orders_by_name_and_paginates(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _agent('agent.z', 'user.one', 'Same', None),
                _agent('agent.a', 'user.one', 'Same', None),
                _agent('agent.b', 'user.one', 'Before', None),
            ]
        )
        await session.commit()

        agents, total = await AgentRepository(session).alist_page(
            owner_id=None,
            keyword=None,
            page=2,
            page_size=1,
        )

    assert total == 3
    assert [agent.agent_id for agent in agents] == ['agent.a']


def _agent(
    agent_id: str,
    owner_id: str,
    name: str,
    description: str | None,
    *,
    status: str = 'draft',
    deleted_at: int | None = None,
) -> AgentORM:
    return AgentORM(
        agent_id=agent_id,
        owner_id=owner_id,
        name=name,
        description=description,
        status=status,
        agent_type='react',
        model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
        deleted_at=deleted_at,
    )
