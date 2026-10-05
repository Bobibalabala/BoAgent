"""Agent 应用服务测试。"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.http.exceptions import NotFoundError
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage


@pytest.mark.asyncio
async def test_create_agent_forces_owner_and_draft(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        agent = await AgentService(
            session,
            AgentSpecStorage(tmp_path),
        ).acreate(
            actor_id='user.one',
            name='  Assistant  ',
            description=' desc ',
            agent_type='planning',
            model_id=None,
            model_config={'temperature': 0.7},
            agent_config={'max_iterations': 10},
            prompt={'system': 'prompt', 'developer': None},
            tool_ids=['tool.one'],
            mcp_ids=[],
            skill_ids=[],
        )

    assert agent.owner_id == 'user.one'
    assert agent.name == 'Assistant'
    assert agent.description == 'desc'
    assert agent.status == 'draft'
    assert agent.enabled == 1
    assert agent.agent_type == 'planning'
    assert agent.model_config == {'temperature': 0.7}
    assert AgentSpecStorage(tmp_path).path_for(agent.agent_id).exists()


@pytest.mark.asyncio
async def test_update_resets_published_agent_to_draft(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one', status='published')
        session.add(source)
        await session.commit()

        updated = await AgentService(session).aupdate(
            'agent.saved',
            actor_id='user.one',
            changes={'agent_config': {'max_iterations': 20}},
        )

    assert updated.status == 'draft'
    assert updated.agent_config == {'max_iterations': 20}


@pytest.mark.asyncio
async def test_archive_persists_state_and_removes_runtime_spec(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one')
        session.add(source)
        await session.commit()
        storage = AgentSpecStorage(tmp_path)
        storage.save(source)

        archived = await AgentService(session, storage).aarchive(
            'agent.saved',
            actor_id='user.one',
        )
        await session.refresh(source)

    assert archived.status == 'archived'
    assert source.status == 'archived'
    assert not storage.path_for('agent.saved').exists()


@pytest.mark.asyncio
async def test_non_owner_cannot_read_agent(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(_agent('agent.saved', 'user.one'))
        await session.commit()

        with pytest.raises(NotFoundError):
            await AgentService(session).aget('agent.saved', actor_id='user.two')


@pytest.mark.asyncio
async def test_duplicate_copies_configuration_for_new_owner(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one')
        source.agent_type = 'planning'
        source.model_id = 'model.one'
        source.enabled = 0
        source.model_config = {'temperature': 0.5}
        source.agent_config = {'max_iterations': 5}
        source.tool_ids = ['tool.one']
        session.add(source)
        await session.commit()

        duplicate = await AgentService(session).aduplicate(
            'agent.saved',
            actor_id='user.two',
            is_admin=True,
        )

    assert duplicate.agent_id != source.agent_id
    assert duplicate.owner_id == 'user.two'
    assert duplicate.name == 'Assistant-复制版'
    assert duplicate.status == 'draft'
    assert duplicate.enabled == 1
    assert duplicate.agent_type == 'planning'
    assert duplicate.model_id == 'model.one'
    assert duplicate.model_config == {'temperature': 0.5}
    assert duplicate.agent_config == {'max_iterations': 5}
    assert duplicate.tool_ids == ['tool.one']


@pytest.mark.asyncio
async def test_set_enabled_requires_owner_and_updates_state(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        session.add(_agent('agent.saved', 'user.one'))
        await session.commit()
        storage = AgentSpecStorage(tmp_path)
        storage.save(await session.get(AgentORM, 'agent.saved'))
        service = AgentService(session, storage)

        disabled = await service.aset_enabled(
            'agent.saved',
            False,
            actor_id='user.one',
        )
        assert disabled.enabled == 0
        assert storage.path_for('agent.saved').exists()

        enabled = await service.aset_enabled(
            'agent.saved',
            True,
            actor_id='user.one',
        )
        assert enabled.enabled == 1
        assert storage.path_for('agent.saved').exists()

        with pytest.raises(NotFoundError):
            await service.aset_enabled(
                'agent.saved',
                True,
                actor_id='user.two',
            )


@pytest.mark.asyncio
async def test_soft_delete_disables_agent(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one')
        session.add(source)
        await session.commit()
        storage = AgentSpecStorage(tmp_path)
        storage.save(source)
        deleted = await AgentService(session, storage).asoft_delete(
            'agent.saved',
            actor_id='user.one',
        )

    assert deleted.deleted_at is not None
    assert deleted.enabled == 0
    assert not storage.path_for('agent.saved').exists()


def _agent(
    agent_id: str,
    owner_id: str,
    *,
    status: str = 'draft',
) -> AgentORM:
    return AgentORM(
        agent_id=agent_id,
        owner_id=owner_id,
        name='Assistant',
        description=None,
        status=status,
        enabled=1,
        agent_type='react',
        model_config={},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=[],
        mcp_ids=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
    )
