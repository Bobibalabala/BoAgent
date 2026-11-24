"""Agent 应用服务测试。"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.http.exceptions import NotFoundError
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.tools.infrastructure.orm import ToolORM


@pytest.mark.asyncio
async def test_create_agent_forces_owner_and_draft(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        session.add(_tool('tool.one'))
        agent = await AgentService(
            session,
            AgentSpecStorage(tmp_path),
        ).acreate(
            actor_id='user.one',
            name='  Assistant  ',
            description=' desc ',
            agent_type='planning',
            model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {'temperature': 0.7}}}},
            agent_config={'max_iterations': 10},
            prompt={'system': 'prompt', 'developer': None},
            tool_ids=['tool.one'],
            mcp_bindings=[],
            skill_ids=[],
        )

    assert agent.owner_id == 'user.one'
    assert agent.name == 'Assistant'
    assert agent.description == 'desc'
    assert agent.status == 'draft'
    assert agent.enabled == 1
    assert agent.agent_type == 'planning'
    assert agent.model_config == {'models': {'chat': {'model_id': 'model.saved', 'config': {
        'temperature': 0.7,
        'timeout': 30,
        'retry_policy': {'max_retries': 2},
    }}}}
    spec = AgentSpecStorage(tmp_path).path_for(agent.agent_id).read_text()
    assert 'tool.one' in spec
    assert AgentSpecStorage(tmp_path).path_for(agent.agent_id).exists()


@pytest.mark.asyncio
async def test_create_agent_materializes_chat_role_into_runtime_spec(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    async with async_session_factory() as session:
        model = ModelORM(
            model_id='model.chat',
            provider='openai_compatible',
            model_kind='chat',
            base_url='https://example.com/v1',
            model_name='chat-model',
            model_alias='Chat Model',
            api_key_ciphertext=None,
            enabled=1,
            tags=[],
            probe_status='succeeded',
            confirmed_capabilities={'operations': [{'name': 'chat'}]},
            created_at=1,
            updated_at=1,
        )
        session.add(model)
        session.add(_tool('tool.one'))
        agent = await AgentService(
            session,
            AgentSpecStorage(tmp_path),
        ).acreate(
            actor_id='user.one',
            name='Assistant',
            description=None,
            agent_type='react',
            model_config={'models': {'chat': {'model_id': 'model.chat', 'config': {}}}},
            agent_config={},
            prompt={},
            tool_ids=['tool.one'],
            mcp_bindings=[],
            skill_ids=[],
        )

    spec = AgentSpecStorage(tmp_path).path_for(agent.agent_id).read_text()
    assert '"primary_model": "chat-model"' in spec
    assert '"model_kind": "chat"' in spec


@pytest.mark.asyncio
async def test_update_resets_published_agent_to_draft(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one', status='published')
        session.add(_tool('tool.one'))
        source.tool_ids = ['tool.one']
        session.add(source)
        await session.commit()

        updated = await AgentService(session).aupdate(
            'agent.saved',
            actor_id='user.one',
            changes={'agent_config': {'max_iterations': 20}},
        )

    assert updated.status == 'draft'
    assert updated.agent_config == {'context': {'history_turns': 10}, 'max_iterations': 20}


@pytest.mark.asyncio
async def test_update_rejects_duplicate_tool_ids_without_changing_agent(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        source = _agent('agent.saved', 'user.one')
        source.tool_ids = ['tool.one']
        session.add_all([source, _tool('tool.one')])
        await session.commit()

        with pytest.raises(Exception, match='duplicate selected tool'):
            await AgentService(session).aupdate(
                'agent.saved',
                actor_id='user.one',
                changes={'tool_ids': ['tool.one', 'tool.one']},
            )

        assert source.tool_ids == ['tool.one']


@pytest.mark.asyncio
async def test_create_rejects_unavailable_tool_before_saving_agent(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        unavailable = _tool('tool.unavailable')
        unavailable.implementation_available = 0
        session.add(unavailable)

        with pytest.raises(Exception, match='selected tool is unavailable'):
            await AgentService(session).acreate(
                actor_id='user.one',
                name='Assistant',
                description=None,
                agent_type='react',
                model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
                agent_config={},
                prompt={},
                tool_ids=['tool.unavailable'],
                mcp_bindings=[],
                skill_ids=[],
            )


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
        source.model_config = {'models': {'chat': {'model_id': 'model.one', 'config': {
            'temperature': 0.5,
            'timeout': 30,
            'retry_policy': {'max_retries': 2},
        }}}}
        source.agent_config = {'max_iterations': 5}
        source.tool_ids = ['tool.one']
        session.add(_tool('tool.one'))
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
    assert duplicate.model_config == {'models': {'chat': {'model_id': 'model.one', 'config': {
        'temperature': 0.5,
        'timeout': 30,
        'retry_policy': {'max_retries': 2},
    }}}}
    assert duplicate.agent_config == {'context': {'history_turns': 10}, 'max_iterations': 5}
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
        model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
    )


def _tool(tool_id: str) -> ToolORM:
    return ToolORM(
        tool_id=tool_id,
        tool_type='builtin',
        name='get_time',
        description='Get current time',
        input_schema={},
        config={},
        enabled=1,
        implementation_available=1,
        version=1,
        created_at=1,
        updated_at=1,
    )
