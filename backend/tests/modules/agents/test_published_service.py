"""Agent 发布版本应用服务测试。"""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.published_orm import AgentPublishedORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.tools.infrastructure.orm import ToolORM


@pytest.mark.asyncio
async def test_publish_creates_immutable_snapshot_and_advances_version(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        tool = ToolORM(
            tool_id='tool.saved',
            tool_type='http',
            name='example',
            description='HTTP tool',
            input_schema={},
            config={
                'url': 'https://example.com',
                'headers': {'Authorization': 'secret-token', 'Accept': 'application/json'},
                'auth': {'token': 'plain-secret', 'token_ref': 'credential.ref'},
            },
            enabled=1,
            implementation_available=1,
            version=4,
            created_at=1,
            updated_at=1,
        )
        agent = _agent()
        model = _model()
        agent.tool_ids = ['tool.saved']
        session.add_all([agent, model, tool])
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))

        first = await service.apublish(
            'agent.saved',
            actor_id='user.one',
            release_note='  Initial release  ',
        )
        first_snapshot = dict(first.snapshot)
        assert first.release_note == 'Initial release'
        assert 'release_note' not in first.snapshot
        agent.name = 'Draft change'
        agent.status = 'draft'
        second = await service.apublish(
            'agent.saved',
            actor_id='user.one',
            release_note='Second release',
        )
        await session.refresh(first)

        assert (first.version, second.version) == (1, 2)
        assert first.snapshot == first_snapshot
        assert first.snapshot['model_config']['models']['chat']['model_id'] == model.model_id
        assert 'api_key_ciphertext' not in first.snapshot
        assert first.snapshot['tool_ids'] == ['tool.saved']
        assert first.snapshot['tools'][0]['version'] == 4
        snapshot_text = str(first.snapshot['tools'])
        assert 'secret-token' not in snapshot_text
        assert 'plain-secret' not in snapshot_text
        assert first.snapshot['tools'][0]['config']['auth'] == {
            'token_ref': 'credential.ref',
        }
        assert agent.published_version == second.version_id
        assert agent.status == 'published'
        assert AgentSpecStorage(tmp_path).path_for('agent.saved', 'published').exists()


@pytest.mark.asyncio
async def test_publish_without_or_blank_release_note_stores_null(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        session.add_all([agent, _model()])
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))

        first = await service.apublish('agent.saved', actor_id='user.one')
        agent.status = 'draft'
        second = await service.apublish(
            'agent.saved',
            actor_id='user.one',
            release_note='  \n  ',
        )

        assert first.release_note is None
        assert second.release_note is None


@pytest.mark.asyncio
async def test_publish_rejects_overlong_release_note_before_creating_version(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        session.add_all([agent, _model()])
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))

        with pytest.raises(ConflictError, match='release note is too long'):
            await service.apublish(
                'agent.saved',
                actor_id='user.one',
                release_note='x' * 501,
            )

        assert await service.alist_versions('agent.saved', actor_id='user.one') == []
        assert agent.published_version is None


@pytest.mark.asyncio
@pytest.mark.parametrize('status', ['published', 'archived'])
async def test_publish_rejects_non_draft_agent_without_changing_versions(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    status: str,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        agent.status = status
        agent.published_version = 'version.current'
        session.add_all([agent, _model()])
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))

        with pytest.raises(ConflictError, match='only draft agents can be published'):
            await service.apublish('agent.saved', actor_id='user.one')

        assert agent.published_version == 'version.current'
        assert await service.alist_versions('agent.saved', actor_id='user.one') == []


@pytest.mark.asyncio
async def test_release_note_remains_immutable_after_later_publication(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        session.add_all([agent, _model()])
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))

        first = await service.apublish(
            'agent.saved',
            actor_id='user.one',
            release_note='First release',
        )
        agent.status = 'draft'
        second = await service.apublish(
            'agent.saved',
            actor_id='user.one',
            release_note='Second release',
        )
        await session.refresh(first)

        assert first.release_note == 'First release'
        assert second.release_note == 'Second release'


@pytest.mark.asyncio
async def test_publish_spec_failure_keeps_old_pointer_and_published_file(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        session.add_all([agent, _model()])
        await session.commit()
        storage = AgentSpecStorage(tmp_path)
        service = AgentService(session, storage)
        original = await service.apublish('agent.saved', actor_id='user.one', release_note='Original')
        previous_bytes = storage.path_for('agent.saved', 'published').read_bytes()
        agent.name = 'New draft'
        agent.status = 'draft'

        def fail_save(*args: object, **kwargs: object) -> None:
            raise OSError('disk full')

        monkeypatch.setattr(storage, 'save_published', fail_save)
        with pytest.raises(OSError, match='disk full'):
            await service.apublish('agent.saved', actor_id='user.one', release_note='Next')
        versions = await service.alist_versions('agent.saved', actor_id='user.one')

        assert agent.published_version == original.version_id
        assert storage.path_for('agent.saved', 'published').read_bytes() == previous_bytes
        assert [version.version for version in versions] == [2, 1]
        assert versions[0].version_id != agent.published_version


@pytest.mark.asyncio
async def test_rollback_restores_draft_without_switching_published_version(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        session.add_all([agent, _model()])
        await session.commit()
        storage = AgentSpecStorage(tmp_path)
        service = AgentService(session, storage)
        first = await service.apublish('agent.saved', actor_id='user.one')
        await service.aupdate(
            'agent.saved',
            actor_id='user.one',
            changes={'name': 'Changed'},
        )
        current_published = storage.path_for('agent.saved', 'published').read_bytes()

        restored = await service.arollback(
            'agent.saved',
            first.version_id,
            actor_id='user.one',
        )

        assert restored.name == 'Assistant'
        assert restored.status == 'draft'
        assert restored.published_version == first.version_id
        assert storage.path_for('agent.saved', 'published').read_bytes() == current_published


@pytest.mark.asyncio
async def test_rollback_rejects_version_owned_by_another_agent(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        other = _agent('agent.other')
        version = AgentPublishedORM(
            version_id='agent_version.other',
            agent_id=other.agent_id,
            version=1,
            snapshot=AgentSpecStorage.snapshot_from_agent(other),
            published_by='user.one',
            published_at=1,
        )
        session.add_all([agent, other, version])
        await session.commit()

        with pytest.raises(NotFoundError):
            await AgentService(session, AgentSpecStorage(tmp_path)).arollback(
                agent.agent_id,
                version.version_id,
                actor_id='user.one',
            )


@pytest.mark.asyncio
async def test_agent_response_metadata_falls_back_to_latest_version_when_pointer_is_stale(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    async with async_session_factory() as session:
        agent = _agent()
        agent.published_version = 'agent_version.missing'
        published = AgentPublishedORM(
            version_id='agent_version.latest',
            agent_id=agent.agent_id,
            version=7,
            snapshot={'name': 'Published Assistant'},
            release_note=None,
            published_by='user.one',
            published_at=1,
        )
        session.add_all([agent, published])
        await session.commit()

        result = await AgentService(session, AgentSpecStorage(tmp_path)).aget(
            agent.agent_id,
            actor_id='user.one',
        )

        attached = getattr(result, '_published_version_record')
        assert attached is not None
        assert attached.version == 7
        assert attached.snapshot['name'] == 'Published Assistant'


def _agent(agent_id: str = 'agent.saved') -> AgentORM:
    return AgentORM(
        agent_id=agent_id,
        owner_id='user.one',
        name='Assistant',
        description='description',
        status='draft',
        enabled=1,
        agent_type='react',
        model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {'temperature': 0.4}}}},
        agent_config={'max_iterations': 5},
        prompt={'system': 'prompt', 'developer': None},
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
    )


def _model() -> ModelORM:
    return ModelORM(
        model_id='model.saved',
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name='model-a',
        model_alias='Model A',
        api_key_ciphertext='ciphertext-secret',
        enabled=1,
        tags=[],
        probe_status='unknown',
        confirmed_capabilities={},
        created_at=1,
        updated_at=1,
    )
