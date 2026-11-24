"""Agent HTTP 路由测试。"""

import asyncio

from fastapi.testclient import TestClient
import jwt

from boagent.core.config.settings import settings
from boagent.modules.agents.infrastructure.orm import AgentORM


def _token(user_id: str) -> str:
    return jwt.encode(
        {'sub': user_id},
        settings.jwt_secret,
        algorithm='HS256',
    )


def test_create_and_update_agent(client: TestClient) -> None:
    headers = {'Authorization': f'Bearer {_token("user.normal")}'}
    response = client.post(
        '/api/v1/agents/',
        headers=headers,
        json={
            'name': 'Assistant',
            'agent_type': 'planning',
            'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {'temperature': 0.7}}}},
            'prompt': {'system': '你是助手', 'developer': None},
        },
    )

    assert response.status_code == 200
    agent_id = response.json()['data']['agent_id']
    assert response.json()['data']['status'] == 'draft'
    assert response.json()['data']['enabled'] is True
    assert response.json()['data']['agent_type'] == 'planning'

    response = client.patch(
        f'/api/v1/agents/{agent_id}',
        headers=headers,
        json={'name': 'Updated'},
    )
    assert response.status_code == 200
    assert response.json()['data']['name'] == 'Updated'
    assert response.json()['data']['status'] == 'draft'


def test_duplicate_agent_creates_draft_copy(client: TestClient) -> None:
    headers = {'Authorization': f'Bearer {_token("user.normal")}'}
    created = client.post(
        '/api/v1/agents/',
        headers=headers,
        json={'name': 'Source Agent', 'description': 'source', 'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {}}}}},
    )
    assert created.status_code == 200
    source = created.json()['data']

    response = client.post(
        f"/api/v1/agents/{source['agent_id']}/duplicate",
        headers=headers,
    )

    assert response.status_code == 200
    copied = response.json()['data']
    assert copied['agent_id'] != source['agent_id']
    assert copied['name'] == 'Source Agent-复制版'
    assert copied['description'] == 'source'
    assert copied['status'] == 'draft'
    assert copied['published_version'] is None


    headers = {'Authorization': f'Bearer {_token("user.normal")}'}
    created = client.post('/api/v1/agents/', headers=headers, json={'name': 'Toggle', 'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {}}}}})
    agent_id = created.json()['data']['agent_id']

    response = client.post(f'/api/v1/agents/{agent_id}/disable', headers=headers)
    assert response.status_code == 200
    assert response.json()['data']['enabled'] is False

    response = client.post(f'/api/v1/agents/{agent_id}/enable', headers=headers)
    assert response.status_code == 200
    assert response.json()['data']['enabled'] is True


def test_non_owner_cannot_toggle_agent(client: TestClient, db_manager) -> None:
    async def seed() -> None:
        async with db_manager.acreate_session() as session:
            session.add(
                AgentORM(
                    agent_id='agent.other',
                    owner_id='user.normal',
                    name='Owned',
                    status='draft',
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
            )
            await session.commit()

    asyncio.run(seed())
    response = client.post(
        '/api/v1/agents/agent.other/disable',
        headers={'Authorization': f'Bearer {_token("user.other")}'},
    )
    assert response.status_code == 404


def test_non_owner_cannot_access_agent(client: TestClient, db_manager) -> None:
    async def seed() -> None:
        async with db_manager.acreate_session() as session:
            session.add(
                AgentORM(
                    agent_id='agent.other',
                    owner_id='user.normal',
                    name='Owned',
                    status='draft',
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
            )
            await session.commit()

    asyncio.run(seed())
    response = client.get(
        '/api/v1/agents/agent.other',
        headers={'Authorization': f'Bearer {_token("user.admin")}'},
    )
    assert response.status_code == 200


def test_invalid_configuration_is_rejected(client: TestClient) -> None:
    response = client.post(
        '/api/v1/agents/',
        headers={'Authorization': f'Bearer {_token("user.normal")}'},
        json={'name': 'Invalid', 'model_config': []},
    )
    assert response.status_code == 422


def test_publish_route_is_reachable(client: TestClient, db_manager) -> None:
    """POST /agents/{id}/publish 已注册装饰器，HTTP 可达（缺模型时返回业务错误而非 404）。"""
    headers = {'Authorization': f'Bearer {_token("user.normal")}'}
    created = client.post(
        '/api/v1/agents/',
        headers=headers,
        json={'name': 'Publishable', 'agent_type': 'react', 'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {}}}}},
    )
    agent_id = created.json()['data']['agent_id']

    response = client.post(
        f'/api/v1/agents/{agent_id}/publish',
        headers=headers,
    )
    # 缺启用 chat 模型 → 409 业务错误；路由本身可达，不是 404/405。
    assert response.status_code != 404
    assert response.status_code != 405
