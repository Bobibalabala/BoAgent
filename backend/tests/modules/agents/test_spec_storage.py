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
            'config': {
                'timeout': 30,
                'retry_policy': {'max_retries': 2},
            },
            'roles': {
                'chat': {
                    'provider': 'openai_compatible',
                    'model_name': 'model-a',
                    'model_kind': 'chat',
                    'base_url': 'https://example.com/v1',
                    'api_key': 'ciphertext',
                    'config': {
                        'timeout': 30,
                        'retry_policy': {'max_retries': 2},
                    },
                },
            },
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


def test_published_spec_projects_chat_role_to_primary_model(tmp_path: Path) -> None:
    snapshot = {
        'name': 'Assistant',
        'agent_type': 'react',
        'model_config': {
            'models': {
                'chat': {'model_id': 'model.chat', 'config': {'temperature': 0.5}},
                'image_generation': {'model_id': 'model.image', 'config': {'size': '1024x1024'}},
            }
        },
        'agent_config': {},
        'prompt': {},
    }
    chat = _model()
    chat.model_id = 'model.chat'
    image = ModelORM(
        model_id='model.image',
        provider='openai_compatible',
        model_kind='image',
        base_url='https://images.example/v1',
        model_name='image-model',
        model_alias='Image Model',
        api_key_ciphertext='image-ciphertext',
        enabled=1,
        tags=[],
        probe_status='succeeded',
        confirmed_capabilities={'operations': [{'name': 'image_generation'}]},
        created_at=1,
        updated_at=1,
    )

    AgentSpecStorage(tmp_path).save_published(
        'agent.saved',
        snapshot,
        model_roles={'chat': chat, 'image_generation': image},
    )
    payload = json.loads(
        AgentSpecStorage(tmp_path).path_for('agent.saved', 'published').read_text(),
    )

    assert payload['model']['model_kind'] == 'chat'
    assert payload['model']['primary_model'] == 'model-a'
    assert payload['model']['roles']['image_generation']['model_kind'] == 'image'


    agent = _agent()
    storage = AgentSpecStorage(tmp_path)
    storage.save(agent)

    agent.name = 'Updated'
    storage.save(agent)

    path = storage.path_for(agent.agent_id)
    assert json.loads(path.read_text(encoding='utf-8'))['agent_info']['name'] == 'Updated'
    assert list(path.parent.glob('.spec-*.tmp')) == []


def test_published_spec_preserves_both_image_roles_from_model_records(tmp_path: Path) -> None:
    snapshot = {
        'name': 'Image Agent',
        'agent_type': 'react',
        'model_config': {
            'models': {
                'chat': {'model_id': 'model.chat', 'config': {}},
                'image_generation': {'model_id': 'model.image', 'config': {}},
                'image_editing': {'model_id': 'model.image', 'config': {}},
            },
        },
        'agent_config': {},
        'prompt': {},
    }
    chat = _model()
    chat.model_id = 'model.chat'
    image = ModelORM(
        model_id='model.image',
        provider='google',
        model_kind='image',
        base_url='https://gemini.example/v1beta',
        model_name='gemini-image',
        model_alias='Gemini Image',
        api_key_ciphertext='ciphertext-image',
        enabled=1,
        tags=[],
        probe_status='succeeded',
        confirmed_capabilities={
            'operations': [
                {'name': 'image_generation'},
                {'name': 'image_editing'},
            ],
        },
        created_at=1,
        updated_at=1,
    )

    AgentSpecStorage(tmp_path).save_published(
        'agent.image',
        snapshot,
        model_roles={'chat': chat, 'image_generation': image, 'image_editing': image},
    )
    payload = json.loads(
        AgentSpecStorage(tmp_path).path_for('agent.image', 'published').read_text(),
    )

    assert payload['model']['roles']['image_generation']['provider'] == 'google'
    assert payload['model']['roles']['image_editing']['provider'] == 'google'
    assert payload['model']['roles']['image_editing']['base_url'] == 'https://gemini.example/v1beta'
    assert payload['model']['roles']['image_editing']['api_key'] == 'ciphertext-image'
    assert payload['model']['roles']['image_editing']['model_kind'] == 'image'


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


def test_save_all_rebuilds_published_when_draft_edited(tmp_path: Path) -> None:
    """草稿被编辑后 status=draft，但只要 published_version 指向可用快照，published spec 仍重建。

    回归条件：旧实现用 ``status != 'draft'`` 判断是否写 published，
    导致「发布过、又编辑过」的 Agent（status 被重置为 draft、指针保留）
    重启后丢失 published/spec.json。正确依据是 published_version 非空。
    """
    agent = _agent()
    agent.status = 'draft'
    agent.published_version = 'agent_version.edited'
    snapshot = {
        'name': 'Assistant',
        'agent_type': 'planning',
        'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
        'prompt': {'system': None, 'developer': None},
        'agent_config': {},
        'tools': [],
        'mcps': [],
    }
    storage = AgentSpecStorage(tmp_path)

    storage.save_all([agent], published_snapshots={'agent_version.edited': snapshot})

    # draft 始终重建
    draft_payload = json.loads(
        storage.path_for(agent.agent_id, 'draft').read_text(encoding='utf-8')
    )
    assert draft_payload['agent_info']['version'] == 'draft'
    # published 即便 status=draft 也必须存在，来自不可变快照
    published_path = storage.path_for(agent.agent_id, 'published')
    assert published_path.exists()
    published_payload = json.loads(published_path.read_text(encoding='utf-8'))
    assert published_payload['agent_info']['version'] == 'published'


def test_save_all_skips_published_when_pointer_missing(tmp_path: Path) -> None:
    """published_version 非空但找不到对应快照时，仅重建 draft，不报错。"""
    agent = _agent()
    agent.published_version = 'agent_version.missing'
    storage = AgentSpecStorage(tmp_path)

    storage.save_all([agent], published_snapshots={})

    assert storage.path_for(agent.agent_id, 'draft').exists()
    assert not storage.path_for(agent.agent_id, 'published').exists()


def _model() -> ModelORM:
    return ModelORM(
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
        model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=None,
        mcp_bindings=[],
        skill_ids=None,
        created_at=1,
        updated_at=1,
    )
