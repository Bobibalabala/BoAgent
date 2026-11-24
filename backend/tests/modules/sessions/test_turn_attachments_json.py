"""Published Turn attachment JSON persistence tests."""

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession
import json

import fakeredis
import pytest
import pytest_asyncio

from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.core.infra.cache import RedisClient
from boagent.modules.sessions.public import PublicSessionsCapability


@pytest_asyncio.fixture
async def redis_cache() -> RedisClient:
    cache = RedisClient()
    previous = cache._async_client
    cache._async_client = fakeredis.FakeAsyncRedis(decode_responses=True)
    yield cache
    await cache._async_client.aclose()
    cache._async_client = previous


@pytest.mark.asyncio
async def test_published_turn_stages_user_message_and_marks_persisted(
    redis_cache: RedisClient,
) -> None:
    attachments = [{
        'file_id': 'file_1',
        'filename': 'report.txt',
        'mime_type': 'text/plain',
        'size': 5,
        'object_key': 'sessions/session_1/attachments/file_1',
        'block_index': 1,
    }]
    query = {'blocks': [
        {'type': 'text', 'text': 'summarize'},
        {'type': 'file', 'file_id': 'file_1'},
    ]}
    await PublicSessionsCapability.stage_turn_message(
        redis_cache,
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
        turn_id='turn_1',
        turn_index=1,
        query=query,
        attachments=attachments,
    )

    key = 'agent:conversation:session:session_1'
    payload = json.loads(await redis_cache.aget(key))
    staged = payload['turns'][0]
    assert staged['messages'][0]['role'] == 'user'
    assert staged['messages'][0]['blocks'] == query['blocks']
    assert staged['attachments'] == attachments
    assert staged['persistence_status'] == 'staged'

    await PublicSessionsCapability.finalize_staged_turn(
        redis_cache,
        session_id='session_1',
        turn_id='turn_1',
        status='completed',
        answer={'blocks': [{'type': 'text', 'text': 'done'}], 'tool_calls': []},
    )
    await PublicSessionsCapability.mark_staged_turn_persisted(
        redis_cache,
        session_id='session_1',
        turn_id='turn_1',
    )
    payload = json.loads(await redis_cache.aget(key))
    assert payload['turns'][0]['messages'][1]['role'] == 'assistant'
    assert payload['turns'][0]['persistence_status'] == 'persisted'


@pytest.mark.asyncio
async def test_prepare_turn_persists_attachment_metadata_on_turn_json(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(SessionORM(
            session_id='session_1',
            owner_id='user_1',
            agent_id='agent_1',
            title=None,
            created_at=1,
            updated_at=1,
        ))
        await session.flush()
        metadata = [{
            'file_id': 'file_1',
            'filename': 'note.txt',
            'mime_type': 'text/plain',
            'size': 4,
            'object_key': 'sessions/session_1/attachments/file_1',
            'owner_id': 'user_1',
            'agent_id': 'agent_1',
            'session_id': 'session_1',
            'block_index': 1,
        }]
        _, turn = await PublicSessionsCapability.prepare_turn(
            session,
            owner_id='user_1',
            agent_id='agent_1',
            agent_version_id='version_1',
            query={'blocks': [
                {'type': 'text', 'text': 'question'},
                {'type': 'file', 'file_id': 'file_1'},
            ]},
            session_id='session_1',
            turn_id=None,
            attachments=metadata,
        )
        assert turn.attachments == metadata
        assert turn.query['blocks'][1]['file_id'] == 'file_1'
        assert 'content' not in turn.attachments[0]
        session_record = await session.get(SessionORM, 'session_1')
        assert session_record is not None
        assert session_record.title == 'question'
        snapshots = await PublicSessionsCapability.get_attachment_snapshots(
            session,
            session_id='session_1',
            owner_id='user_1',
            file_ids=['file_1'],
        )
        assert snapshots['file_1']['object_key'] == metadata[0]['object_key']
        await PublicSessionsCapability.finalize_turn(
            session,
            turn.turn_id,
            status='completed',
            answer={'blocks': [{'type': 'text', 'text': 'done'}], 'tool_calls': []},
            assets=[{
                'asset_id': 'asset.1',
                'type': 'image',
                'source': 'image_generation',
                'owner_id': 'user_1',
                'agent_id': 'agent_1',
                'object_key': 'boagent/images/asset.1.png',
                'mime_type': 'image/png',
            }],
        )
        assert turn.assets[0]['asset_id'] == 'asset.1'
        _, reused_turn = await PublicSessionsCapability.prepare_turn(
            session,
            owner_id='user_1',
            agent_id='agent_1',
            agent_version_id='version_1',
            query={'blocks': [
                {'type': 'text', 'text': 'use it again'},
                {'type': 'file', 'file_id': 'file_1'},
            ]},
            session_id='session_1',
            turn_id=None,
            attachments=[snapshots['file_1']],
        )
        assert reused_turn.attachments[0]['object_key'] == turn.attachments[0]['object_key']

@pytest.mark.asyncio
async def test_attachment_snapshot_rejects_another_owner(
    async_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with async_session_factory() as session:
        session.add(SessionORM(
            session_id='session_2',
            owner_id='user_1',
            agent_id='agent_1',
            title=None,
            created_at=1,
            updated_at=1,
        ))
        await session.flush()
        _, turn = await PublicSessionsCapability.prepare_turn(
            session,
            owner_id='user_1',
            agent_id='agent_1',
            agent_version_id='version_1',
            query={'blocks': [{'type': 'text', 'text': 'question'}]},
            session_id='session_2',
            turn_id=None,
            attachments=[{
                'file_id': 'file_private',
                'filename': 'private.txt',
                'mime_type': 'text/plain',
                'size': 7,
                'object_key': 'sessions/session_2/attachments/file_private',
                'owner_id': 'user_1',
                'agent_id': 'agent_1',
                'session_id': 'session_2',
                'block_index': 1,
            }],
        )
        with pytest.raises(Exception, match='session not found'):
            await PublicSessionsCapability.get_attachment_snapshots(
                session,
                session_id=turn.session_id,
                owner_id='user_2',
                file_ids=['file_private'],
            )
