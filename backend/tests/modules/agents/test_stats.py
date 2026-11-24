"""总览统计路由测试。"""

import asyncio

from fastapi.testclient import TestClient
import jwt

from boagent.core.config.settings import settings
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.sessions.infrastructure.orm import TurnORM


def _token(user_id: str) -> str:
    return jwt.encode({'sub': user_id}, settings.jwt_secret, algorithm='HS256')


def _headers(user_id: str) -> dict[str, str]:
    return {'Authorization': f'Bearer {_token(user_id)}'}


def _agent(
    agent_id: str,
    owner_id: str,
    *,
    name: str | None = None,
    status: str = 'draft',
    enabled: int = 1,
    published_version: str | None = None,
    updated_at: int = 1,
    deleted_at: int | None = None,
) -> AgentORM:
    return AgentORM(
        agent_id=agent_id,
        owner_id=owner_id,
        name=name or agent_id,
        description=None,
        status=status,
        enabled=enabled,
        agent_type='react',
        model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
        agent_config={},
        prompt={'system': None, 'developer': None},
        published_version=published_version,
        tool_ids=[],
        mcp_bindings=[],
        skill_ids=[],
        created_at=1,
        updated_at=updated_at,
        deleted_at=deleted_at,
    )


def _turn(turn_id: str, agent_id: str) -> TurnORM:
    return TurnORM(
        turn_id=turn_id,
        session_id=f'session.{turn_id}',
        agent_id=agent_id,
        agent_version_id='version.1',
        turn_index=1,
        status='completed',
        query={'blocks': []},
        started_at=1,
        created_at=1,
    )


def _seed(db_manager, agents: list[AgentORM], turns: list[TurnORM] | None = None) -> None:
    async def run() -> None:
        async with db_manager.acreate_session() as session:
            session.add_all(agents)
            if turns:
                session.add_all(turns)
            await session.commit()

    asyncio.run(run())


def test_stats_route_is_not_shadowed_by_agent_detail(client: TestClient) -> None:
    response = client.get('/api/v1/agents/stats', headers=_headers('user.normal'))

    assert response.status_code == 200
    data = response.json()['data']
    assert data['agent_total'] == 0
    assert data['recent_agents'] == []


def test_stats_requires_authentication(client: TestClient) -> None:
    response = client.get('/api/v1/agents/stats')

    assert response.status_code == 401


def test_stats_empty_account_returns_zeroed_shape(client: TestClient) -> None:
    response = client.get('/api/v1/agents/stats', headers=_headers('user.normal'))

    data = response.json()['data']
    assert data == {
        'agent_total': 0,
        'agent_running': 0,
        'agent_enabled': 0,
        'enabled_percent': 0,
        'turn_total': 0,
        'status_counts': {'draft': 0, 'published': 0, 'archived': 0},
        'recent_agents': [],
    }


def test_stats_counts_running_by_runtime_eligibility(client: TestClient, db_manager) -> None:
    """编辑后退回 draft 但仍可 stream 的 Agent 必须算作运行中。"""
    _seed(
        db_manager,
        [
            _agent('agent.edited', 'user.normal', status='draft', published_version='version.1'),
            _agent('agent.never', 'user.normal', status='draft'),
            _agent('agent.off', 'user.normal', status='published', enabled=0, published_version='version.2'),
            _agent('agent.live', 'user.normal', status='published', published_version='version.3'),
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']

    assert data['agent_total'] == 4
    assert data['agent_running'] == 2
    assert data['agent_enabled'] == 3
    assert data['enabled_percent'] == 75
    assert data['status_counts'] == {'draft': 2, 'published': 2, 'archived': 0}


def test_stats_excludes_archived_and_deleted(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [
            _agent('agent.live', 'user.normal', published_version='version.1'),
            _agent('agent.archived', 'user.normal', status='archived'),
            _agent('agent.deleted', 'user.normal', deleted_at=10),
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']

    assert data['agent_total'] == 1
    assert data['agent_running'] == 1
    assert data['status_counts']['archived'] == 1


def test_stats_scopes_to_owner_for_normal_user(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [
            _agent('agent.mine', 'user.normal', published_version='version.1'),
            _agent('agent.theirs', 'user.other', published_version='version.2'),
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']

    assert data['agent_total'] == 1
    assert [item['agent_id'] for item in data['recent_agents']] == ['agent.mine']


def test_stats_admin_sees_every_agent(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [
            _agent('agent.mine', 'user.normal', published_version='version.1'),
            _agent('agent.theirs', 'user.other', published_version='version.2'),
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.admin')).json()['data']

    assert data['agent_total'] == 2
    assert data['agent_running'] == 2


def test_stats_recent_agents_ordered_by_update_and_limited(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [
            _agent(f'agent.{index}', 'user.normal', updated_at=index * 10)
            for index in range(7)
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']
    recent = data['recent_agents']

    assert [item['agent_id'] for item in recent] == [
        'agent.6',
        'agent.5',
        'agent.4',
        'agent.3',
        'agent.2',
    ]
    assert all(item['turn_count'] == 0 for item in recent)


def test_stats_includes_per_agent_and_total_turn_counts(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [
            _agent('agent.busy', 'user.normal', updated_at=2),
            _agent('agent.idle', 'user.normal', updated_at=1),
            _agent('agent.theirs', 'user.other', updated_at=3),
        ],
        [
            _turn('turn.1', 'agent.busy'),
            _turn('turn.2', 'agent.busy'),
            _turn('turn.3', 'agent.theirs'),
        ],
    )

    data = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']
    counts = {item['agent_id']: item['turn_count'] for item in data['recent_agents']}

    assert data['turn_total'] == 2
    assert counts == {'agent.busy': 2, 'agent.idle': 0}


def test_stats_recent_agents_expose_runtime_fields(client: TestClient, db_manager) -> None:
    _seed(
        db_manager,
        [_agent('agent.one', 'user.normal', status='draft', published_version='version.9')],
    )

    entry = client.get('/api/v1/agents/stats', headers=_headers('user.normal')).json()['data']['recent_agents'][0]

    assert entry['status'] == 'draft'
    assert entry['enabled'] is True
    assert entry['published_version'] == 'version.9'
    assert entry['updated_at'] == 1
