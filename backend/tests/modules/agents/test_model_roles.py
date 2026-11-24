"""Agent 模型角色配置测试。"""

import json
from pathlib import Path

from boagent.modules.agents.domain.model_roles import normalize_model_roles
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.models.infrastructure.orm import ModelORM


def test_normalize_model_roles_parses_explicit_roles() -> None:
    assert normalize_model_roles({
        'models': {
            'chat': {
                'model_id': 'model.chat',
                'config': {
                    'temperature': 0.4,
                    'timeout': 30,
                    'retry_policy': {'max_retries': 2},
                },
            },
            'image_generation': {'model_id': 'model.image', 'config': {'size': '1024x1024'}},
        },
    }) == {
        'chat': {
            'model_id': 'model.chat',
            'config': {
                'temperature': 0.4,
                'timeout': 30,
                'retry_policy': {'max_retries': 2},
            },
        },
        'image_generation': {'model_id': 'model.image', 'config': {'size': '1024x1024'}},
    }


def test_normalize_model_roles_applies_chat_defaults_and_preserves_overrides() -> None:
    roles = normalize_model_roles({
        'models': {
            'chat': {
                'model_id': 'model.chat',
                'config': {'timeout': 45, 'retry_policy': {'max_retries': 5}},
            },
        },
    })

    assert roles['chat']['config'] == {
        'timeout': 45,
        'retry_policy': {'max_retries': 5},
    }


def test_normalize_model_roles_supplies_default_timeout_and_retry_policy() -> None:
    roles = normalize_model_roles({
        'models': {'chat': {'model_id': 'model.chat', 'config': {}}},
    })

    assert roles['chat']['config'] == {
        'timeout': 30,
        'retry_policy': {'max_retries': 2},
    }


def test_runtime_spec_contains_role_models_without_plaintext_credentials(tmp_path: Path) -> None:
    agent = AgentORM(
        agent_id='agent.roles',
        owner_id='user.one',
        name='Roles',
        status='draft',
        enabled=1,
        workspace_enabled=1,
        agent_type='react',
        model_config={
            'models': {
                'chat': {'model_id': 'model.chat', 'config': {}},
                'image_generation': {
                    'model_id': 'model.image',
                    'config': {'size': '256x256'},
                },
            },
        },
        agent_config={},
        prompt={'system': None, 'developer': None},
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=1,
    )
    chat = _model('model.chat', 'chat', 'ciphertext-chat')
    image = _model('model.image', 'image_generation', 'ciphertext-image')

    AgentSpecStorage(tmp_path).save(
        agent,
        tools=[],
        model_roles={'chat': chat, 'image_generation': image},
    )
    payload = json.loads(
        (tmp_path / 'agents' / 'agent.roles' / 'draft' / 'spec.json').read_text(),
    )

    assert payload['model']['roles']['image_generation']['model_kind'] == 'image_generation'
    assert payload['model']['roles']['image_generation']['api_key'] == 'ciphertext-image'
    assert 'object_key' not in json.dumps(payload)


def _model(model_id: str, model_kind: str, api_key: str) -> ModelORM:
    return ModelORM(
        model_id=model_id,
        provider='openai_compatible',
        model_kind=model_kind,
        base_url='https://example.com/v1',
        model_name=model_id,
        model_alias=model_id,
        api_key_ciphertext=api_key,
        enabled=1,
        tags=[],
        probe_status='succeeded',
        confirmed_capabilities={'operations': [{'name': model_kind}]},
        created_at=1,
        updated_at=1,
    )
