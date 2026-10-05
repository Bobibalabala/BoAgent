"""Agent 运行时 spec 存储测试。"""

import json
from pathlib import Path

from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage


def test_save_writes_runtime_payload_and_excludes_management_fields(
    tmp_path: Path,
) -> None:
    agent = _agent()
    agent.enabled = 0
    agent.status = 'archived'
    agent.owner_id = 'owner.secret'

    storage = AgentSpecStorage(tmp_path)
    storage.save(agent)

    path = tmp_path / 'agents' / agent.agent_id / 'draft' / 'spec.json'
    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload == {
        'agent_info': {
            'agent_id': 'agent.saved',
            'name': 'Assistant',
            'version': 'archived',
        },
        'model': {
            'primary_model': None,
            'provider': None,
            'model_kind': None,
            'config': {},
        },
        'prompt': {'system': None, 'developer': None},
        'agent_config': {},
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


def _agent() -> AgentORM:
    return AgentORM(
        agent_id='agent.saved',
        owner_id='user.one',
        name='Assistant',
        description=None,
        status='draft',
        enabled=1,
        agent_type='react',
        model_id=None,
        model_config={},
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=None,
        mcp_ids=None,
        skill_ids=None,
        created_at=1,
        updated_at=1,
    )
