"""Redis-only debug session and turn history tests."""

import fakeredis
import json
import pytest
import pytest_asyncio

from boagent.core.infra.cache import RedisClient
from boagent.modules.execution.application.debug_session_service import DebugSessionService
from boagent.modules.execution.application.debug_session_service import DebugTurnContext
from boagent.modules.execution.public import PublicDebugSessionsCapability


@pytest_asyncio.fixture
async def cache() -> RedisClient:
    client = RedisClient()
    previous = client._async_client
    client._async_client = fakeredis.FakeAsyncRedis(decode_responses=True)
    yield client
    await client._async_client.aclose()
    client._async_client = previous


@pytest.mark.asyncio
async def test_first_debug_turn_creates_redis_only_session(cache: RedisClient):
    context = await DebugSessionService(cache).aprepare_turn(
        session_id=None,
        owner_id='user_1',
        agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'first'}]},
        history_turns=3,
        attachments=[],
    )
    assert context.session.session_id.startswith('debugsession.')
    assert context.turn.status == 'running'
    assert context.history == []
    assert await cache.aexists(f'agent:debug:session:{context.session.session_id}') == 1
    assert 0 < await cache.attl(f'agent:debug:session:{context.session.session_id}') <= 24 * 60 * 60
    assert 0 < await cache.attl(f'agent:debug:session:{context.session.session_id}') <= 24 * 60 * 60


@pytest.mark.asyncio
async def test_debug_capability_returns_context_object(cache: RedisClient) -> None:
    context = await PublicDebugSessionsCapability.prepare_turn(
        cache,
        session_id=None,
        owner_id='user_1',
        agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'first'}]},
        history_turns=2,
        attachments=[],
    )

    assert isinstance(context, DebugTurnContext)
    assert context.session.session_id.startswith('debugsession.')
    assert context.turn.status == 'running'
    assert context.history == []


@pytest.mark.asyncio
async def test_debug_history_uses_recent_completed_turns(cache: RedisClient):
    service = DebugSessionService(cache)
    first = await service.aprepare_turn(
        session_id=None, owner_id='user_1', agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'first'}]}, history_turns=2, attachments=[],
    )
    await service.afinalize_turn(first.turn.turn_id, status='completed', answer={'blocks': [{'type': 'text', 'text': 'answer'}]})
    raw = await cache.aget(f'agent:debug:session:{first.session.session_id}')
    stored = json.loads(raw)
    assert [message['role'] for message in stored['turns'][0]['messages']] == ['user', 'assistant']
    assert stored['turns'][0]['messages'][0]['blocks'] == first.turn.query['blocks']
    second = await service.aprepare_turn(
        session_id=first.session.session_id, owner_id='user_1', agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'second'}]}, history_turns=2, attachments=[],
    )
    await service.afinalize_turn(second.turn.turn_id, status='completed', answer={'blocks': []})
    third = await service.aprepare_turn(
        session_id=first.session.session_id, owner_id='user_1', agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'third'}]}, history_turns=1, attachments=[],
    )
    assert [turn.query['blocks'][0]['text'] for turn in third.history] == ['second']


@pytest.mark.asyncio
async def test_debug_session_rejects_another_owner(cache: RedisClient):
    service = DebugSessionService(cache)
    context = await service.aprepare_turn(
        session_id=None, owner_id='user_1', agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'private'}]}, history_turns=1, attachments=[],
    )
    with pytest.raises(Exception, match='debug session not found'):
        await service.aprepare_turn(
            session_id=context.session.session_id, owner_id='user_2', agent_id='agent_1',
            query={'blocks': [{'type': 'text', 'text': 'denied'}]}, history_turns=1, attachments=[],
        )


@pytest.mark.asyncio
async def test_debug_generated_asset_is_resolved_from_redis(cache: RedisClient) -> None:
    service = DebugSessionService(cache)
    context = await service.aprepare_turn(
        session_id=None,
        owner_id='user_1',
        agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'draw'}]},
        history_turns=1,
        attachments=[],
    )
    await service.afinalize_turn(
        context.turn.turn_id,
        status='completed',
        answer={
            'blocks': [{'type': 'image', 'asset_id': 'asset.1'}],
            'tool_calls': [{
                'call_id': 'call.1',
                'name': 'image_generation',
                'arguments': {'prompt': 'draw'},
                'result': {'type': 'image', 'asset_id': 'asset.1'},
                'status': 'completed',
            }],
        },
        assets=[{
            'asset_id': 'asset.1',
            'owner_id': 'user_1',
            'agent_id': 'agent_1',
            'object_key': 'boagent/images/asset.1.png',
            'mime_type': 'image/png',
        }],
    )

    asset = await service.aget_generated_asset(
        context.session.session_id,
        owner_id='user_1',
        agent_id='agent_1',
        asset_id='asset.1',
    )

    raw = await cache.aget(f'agent:debug:session:{context.session.session_id}')
    stored = json.loads(raw)
    assert stored['turns'][0]['answer']['tool_calls'][0]['result']['asset_id'] == 'asset.1'
    assert stored['turns'][0]['messages'][-1]['blocks'][0]['asset_id'] == 'asset.1'



    service = DebugSessionService(cache)
    context = await service.aprepare_turn(
        session_id=None, owner_id='user_1', agent_id='agent_1',
        query={'blocks': [{'type': 'text', 'text': 'debug'}]}, history_turns=1, attachments=[],
    )
    await service.areset_session(context.session.session_id, owner_id='user_1', agent_id='agent_1')
    assert await cache.aexists(f'agent:debug:session:{context.session.session_id}') == 0
    assert await cache.aexists(f'agent:debug:turn:{context.turn.turn_id}') == 0
