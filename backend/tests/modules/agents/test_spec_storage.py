"""Agent 运行时 spec 存储测试。"""

import json
from pathlib import Path

import pytest

from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.models.infrastructure.orm import ModelORM


def test_save_writes_runtime_payload_and_excludes_management_fields(
    tmp_path: Path,
) -> None:
    agent = _agent()
    agent.enabled = 0
    agent.status = 'archived'
    agent.owner_id = 'owner.secret'
    agent.workspace_enabled = 0
    model = _model()

    storage = AgentSpecStorage(tmp_path)
    storage.save(agent, model)

    path = tmp_path / 'agents' / agent.agent_id / 'draft' / 'spec.json'
    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload == {
        'agent_info': {
            'agent_id': 'agent.saved',
            'name': 'Assistant',
            'version': 'archived',
            'agent_type': 'planning',
        },
        'model': {
            'primary_model': 'model-a',
            'provider': 'openai_compatible',
            'model_kind': 'chat',
            'base_url': 'https://example.com/v1',
            'api_key': 'ciphertext',
            'config': {},
        },
        'prompt': {'system': None, 'developer': None},
        'agent_config': {'context': {'history_turns': 10}},
        'workspace_enabled': False,
        'tools': [],
        'mcps': [],
        'skills': [],
    }
    assert 'enabled' not in payload
    assert 'owner_id' not in payload
    assert path.parent.is_dir()


def test_save_replaces_existing_spec_atomically(tmp_path: Path) -> None:
    agent = _agent()
    storage = AgentSpecStorage(tmp_path)
    storage.save(agent)

    agent.name = 'Updated'
    storage.save(agent)

    path = storage.path_for(agent.agent_id)
    assert json.loads(path.read_text(encoding='utf-8'))['agent_info']['name'] == 'Updated'
    assert list(path.parent.glob('.spec-*.tmp')) == []


def test_save_copies_encrypted_api_key_without_plaintext(tmp_path: Path) -> None:
    agent = _agent()
    model = _model()
    storage = AgentSpecStorage(tmp_path)

    storage.save(agent, model)

    serialized = storage.path_for(agent.agent_id).read_text(encoding='utf-8')
    assert 'ciphertext' in serialized
    assert 'secret' not in serialized


def test_save_rejects_blank_agent_type(tmp_path: Path) -> None:
    agent = _agent()
    agent.agent_type = '  '

    with pytest.raises(ValueError, match='agent_type is required'):
        AgentSpecStorage(tmp_path).save(agent)


def test_save_without_model_normalizes_model_fields(tmp_path: Path) -> None:
    payload_path = AgentSpecStorage(tmp_path).path_for('agent.saved')
    AgentSpecStorage(tmp_path).save(_agent())

    payload = json.loads(payload_path.read_text(encoding='utf-8'))
    assert payload['model'] == {
        'primary_model': None,
        'provider': None,
        'model_kind': None,
        'base_url': None,
        'api_key': None,
        'config': {},
    }


def test_delete_is_idempotent_and_keeps_agent_directory(tmp_path: Path) -> None:
    agent = _agent()
    storage = AgentSpecStorage(tmp_path)
    storage.save(agent)
    agent_dir = storage.path_for(agent.agent_id).parent.parent

    storage.delete(agent.agent_id)
    storage.delete(agent.agent_id)

    assert not storage.path_for(agent.agent_id).exists()
    assert agent_dir.exists()


def test_save_all_and_delete_all_manage_agent_specs(tmp_path: Path) -> None:
    first = _agent()
    second = _agent()
    second.agent_id = 'agent.second'
    storage = AgentSpecStorage(tmp_path)

    storage.save_all([first, second])
    assert storage.path_for(first.agent_id).exists()
    assert storage.path_for(second.agent_id).exists()

    storage.delete_all()
    assert not storage.path_for(first.agent_id).exists()
    assert not storage.path_for(second.agent_id).exists()


def _model() -> ModelORM:
    return ModelORM(
        model_id='model.saved',
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name='model-a',
        model_alias='Model A',
        api_key_ciphertext='ciphertext',
        enabled=1,
        tags=[],
        probe_status='unknown',
        confirmed_capabilities={},
        created_at=1,
        updated_at=1,
    )


def _agent() -> AgentORM:
    return AgentORM(
        agent_id='agent.saved',
        owner_id='user.one',
        name='Assistant',
        description=None,
        status='draft',
        enabled=1,
        agent_type='planning',
        model_id=None,
        model_config={},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=None,
        mcp_bindings=[],
        skill_ids=None,
        created_at=1,
        updated_at=1,
    )
