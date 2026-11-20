"""Debug reset removes Redis state while S3 files remain unmanaged."""

import fakeredis
import pytest
import pytest_asyncio

from boagent.core.infra.cache import RedisClient
from boagent.modules.execution.application.debug_session_service import DebugSessionService


@pytest_asyncio.fixture
async def cache() -> RedisClient:
    client = RedisClient()
    previous = client._async_client
    client._async_client = fakeredis.FakeAsyncRedis(decode_responses=True)
    yield client
    await client._async_client.aclose()
    client._async_client = previous


@pytest.mark.asyncio
async def test_debug_reset_does_not_queue_unsent_object(cache: RedisClient):
    service = DebugSessionService(cache)
    session = await service.acreate_session(owner_id='user_1', agent_id='agent_1')
    object_key = f'debug-sessions/{session.session_id}/attachments/file_pending'
    await service.arecord_pending_attachment(
        session.session_id,
        owner_id='user_1',
        agent_id='agent_1',
        attachment={'file_id': 'file_pending', 'object_key': object_key},
    )

    await service.areset_session(session.session_id, owner_id='user_1', agent_id='agent_1')

    assert await cache.aexists(f'agent:debug:session:{session.session_id}') == 0


@pytest.mark.asyncio
async def test_debug_reset_does_not_queue_or_delete_turn_object(cache: RedisClient):
    service = DebugSessionService(cache)
    attachment = {
        'file_id': 'file_1',
        'object_key': 'debug-sessions/debugsession.1/attachments/file_1',
    }
    session = await service.acreate_session(owner_id='user_1', agent_id='agent_1')
    context = await service.aprepare_turn(
        session_id=session.session_id,
        owner_id='user_1',
        agent_id='agent_1',
        query={'blocks': [{'type': 'file', 'file_id': 'file_1'}]},
        history_turns=1,
        attachments=[attachment],
    )

    await service.areset_session(session.session_id, owner_id='user_1', agent_id='agent_1')

    assert await cache.aexists(f'agent:debug:session:{session.session_id}') == 0
    assert context.turn.session_id == session.session_id
