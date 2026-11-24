"""Agent spec MCP 快照自包含与凭据保护测试。"""

import json
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.mcp.infrastructure.orm import MCPORM


@pytest.mark.asyncio
async def test_save_agent_writes_self_contained_mcp_config(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    """保存 Agent 后 draft spec.mcps 含完整 config，而非裸 mcp_id 绑定。"""
    async with async_session_factory() as session:
        session.add(_mcp('mcp.docs', namespace='docs', auth_config={}))
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))
        agent = await service.acreate(
            actor_id='user.one',
            name='Assistant',
            description=None,
            agent_type='react',
            model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
            agent_config={},
            prompt={},
            tool_ids=[],
            mcp_bindings=[{'mcp_id': 'mcp.docs', 'allowed_tools': ['search']}],
            skill_ids=[],
        )

    spec_path = AgentSpecStorage(tmp_path).path_for(agent.agent_id)
    payload: dict[str, Any] = json.loads(spec_path.read_text(encoding='utf-8'))
    mcps = payload['mcps']
    assert len(mcps) == 1
    item = mcps[0]
    assert item['mcp_id'] == 'mcp.docs'
    assert item['allowed_tools'] == ['search']
    config = item['config']
    assert config['transport'] == 'streamable_http'
    assert config['tool_namespace'] == 'docs'
    assert config['url'] == 'https://example.com/mcp'
    assert config['timeout'] == 30
    assert 'auth_config' in config
    assert 'auth_ref' not in item


@pytest.mark.asyncio
async def test_save_agent_keeps_encrypted_credentials_only(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    """spec.json 的 auth_config 只存密文，不含明文，也不含 auth_ref。"""
    async with async_session_factory() as session:
        session.add(_mcp(
            'mcp.secure',
            namespace='secure',
            auth_config={'token': 'encrypted-token-ciphertext'},
        ))
        await session.commit()
        service = AgentService(session, AgentSpecStorage(tmp_path))
        agent = await service.acreate(
            actor_id='user.one',
            name='Assistant',
            description=None,
            agent_type='react',
            model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
            agent_config={},
            prompt={},
            tool_ids=[],
            mcp_bindings=[{'mcp_id': 'mcp.secure', 'allowed_tools': ['*']}],
            skill_ids=[],
        )

    spec_path = AgentSpecStorage(tmp_path).path_for(agent.agent_id)
    raw = spec_path.read_text(encoding='utf-8')
    assert 'auth_ref' not in raw
    payload: dict[str, Any] = json.loads(raw)
    auth_config = payload['mcps'][0]['config']['auth_config']
    assert auth_config == {'token': 'encrypted-token-ciphertext'}
    assert 'plaintext' not in raw


@pytest.mark.asyncio
async def test_save_agent_rejects_credential_reference_form(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """MCP 配置为引用名形态时保存报错，引导重新配置为加密直接凭据。"""
    from boagent.core.http.exceptions import ConflictError

    async with async_session_factory() as session:
        session.add(_mcp(
            'mcp.ref',
            namespace='refns',
            auth_config={'token_ref': 'cred_docs'},
        ))
        await session.commit()
        service = AgentService(session)

        with pytest.raises(ConflictError):
            await service.acreate(
                actor_id='user.one',
                name='Assistant',
                description=None,
                agent_type='react',
                model_config={'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
                agent_config={},
                prompt={},
                tool_ids=[],
                mcp_bindings=[{'mcp_id': 'mcp.ref', 'allowed_tools': ['*']}],
                skill_ids=[],
            )


@pytest.mark.asyncio
async def test_rollback_restores_mcp_bindings(
    async_session_factory: async_sessionmaker[AsyncSession],
    tmp_path,
) -> None:
    """回滚到绑定 MCP 的历史版本后，草稿 mcp_bindings 与 draft spec.mcps 恢复。"""
    from boagent.modules.agents.infrastructure.published_orm import AgentPublishedORM

    async with async_session_factory() as session:
        session.add(_mcp('mcp.docs', namespace='docs', auth_config={}))
        agent = _agent('agent.saved', 'user.one')
        agent.mcp_bindings = [{'mcp_id': 'mcp.docs', 'allowed_tools': ['search']}]
        published = AgentPublishedORM(
            version_id='ver.one',
            agent_id='agent.saved',
            version=1,
            snapshot={
                'name': 'Assistant',
                'description': None,
                'agent_type': 'react',
                'model_config': {'models': {'chat': {'model_id': 'model.saved', 'config': {}}}},
                'agent_config': {'context': {'history_turns': 10}},
                'prompt': {'system': None, 'developer': None},
                'tool_ids': [],
                'mcp_bindings': [
                    {'mcp_id': 'mcp.docs', 'allowed_tools': ['search', 'fetch']},
                ],
            },
            published_by='user.one',
            published_at=1,
        )
        session.add_all([agent, published])
        await session.commit()

        storage = AgentSpecStorage(tmp_path)
        restored = await AgentService(session, storage).arollback(
            'agent.saved',
            'ver.one',
            actor_id='user.one',
        )

    assert restored.mcp_bindings == [
        {'mcp_id': 'mcp.docs', 'allowed_tools': ['search', 'fetch']},
    ]
    spec_path = AgentSpecStorage(tmp_path).path_for('agent.saved')
    payload: dict[str, Any] = json.loads(spec_path.read_text(encoding='utf-8'))
    assert payload['mcps']
    assert payload['mcps'][0]['mcp_id'] == 'mcp.docs'
    assert payload['mcps'][0]['allowed_tools'] == ['search', 'fetch']
    assert 'config' in payload['mcps'][0]


def _mcp(
    mcp_id: str,
    *,
    namespace: str,
    auth_config: dict[str, Any],
) -> MCPORM:
    return MCPORM(
        mcp_id=mcp_id,
        name=mcp_id,
        description=None,
        tool_namespace=namespace,
        transport='streamable_http',
        url='https://example.com/mcp',
        command=None,
        args=[],
        env={},
        cwd=None,
        headers={},
        auth_config=auth_config,
        timeout=30.0,
        enabled=1,
        created_by='user.one',
        created_at=1,
        updated_at=1,
    )


def _agent(
    agent_id: str,
    owner_id: str,
    *,
    status: str = 'published',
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
