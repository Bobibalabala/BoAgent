"""Redis-backed attachment upload and lifecycle tests."""

import struct

import fakeredis
import pytest
import pytest_asyncio

from boagent.core.infra.cache import RedisClient
from boagent.modules.attachments.application.service import AttachmentService
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.attachments.domain.models import build_attachment_object_key
from boagent.modules.attachments.public import PublicAttachmentsCapability


class FakeStorage:
    """Collect S3 writes and deletions for service tests."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail_write = False
        self.deleted: list[str] = []

    async def aput(self, key: str, data: bytes, content_type: str) -> None:
        if self.fail_write:
            raise OSError('storage unavailable')
        self.objects[key] = data

    async def aget(self, key: str) -> bytes:
        return self.objects[key]

    async def adelete(self, key: str) -> None:
        self.deleted.append(key)
        self.objects.pop(key, None)


def valid_png() -> bytes:
    return (
        b'\x89PNG\r\n\x1a\n'
        + struct.pack('>I', 13)
        + b'IHDR'
        + struct.pack('>II', 1, 1)
        + b'\x08\x06\x00\x00\x00'
        + b'\x00' * 4
        + struct.pack('>I', 0)
        + b'IEND'
        + struct.pack('>I', 0)
    )


@pytest_asyncio.fixture
async def cache() -> RedisClient:
    client = RedisClient()
    previous = client._async_client
    client._async_client = fakeredis.FakeAsyncRedis(decode_responses=True)
    yield client
    await client._async_client.aclose()
    client._async_client = previous


@pytest.mark.asyncio
async def test_generated_upload_uses_server_filename_and_private_key(cache: RedisClient) -> None:
    storage = FakeStorage()
    metadata = await AttachmentService(storage, cache).aupload_generated(
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
        content=valid_png(),
        mime_type='image/png',
    )

    assert metadata.filename == 'generated.png'
    assert metadata.mime_type == 'image/png'
    assert metadata.object_key == build_attachment_object_key('session_1', metadata.file_id)
    assert metadata.public_dict()['filename'] == 'generated.png'
    assert storage.objects[metadata.object_key] == valid_png()


@pytest.mark.asyncio
async def test_upload_stores_private_object_and_redis_metadata(cache: RedisClient) -> None:
    storage = FakeStorage()
    metadata = await AttachmentService(storage, cache).aupload(
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
        filename='report.txt',
        content=b'hello',
    )
    assert metadata.object_key == build_attachment_object_key('session_1', metadata.file_id)
    assert metadata.extracted_text == 'hello'
    assert metadata.public_dict()['filename'] == 'report.txt'
    assert 'object_key' not in metadata.public_dict()
    assert storage.objects[metadata.object_key] == b'hello'
    assert 0 < await cache.attl(f'attachments:metadata:{metadata.file_id}') <= 24 * 60 * 60
    assert await cache.async_client.zscore('attachments:expiry', metadata.object_key) is None


@pytest.mark.asyncio
async def test_debug_upload_uses_separate_key_without_expiry_index(cache: RedisClient) -> None:
    storage = FakeStorage()
    metadata = await AttachmentService(storage, cache).aupload(
        owner_id='user_1',
        agent_id='agent_1',
        session_id='debugsession_1',
        filename='report.txt',
        content=b'hello',
        mode=AttachmentStorageMode.DEBUG,
    )

    assert metadata.object_key == 'debug-sessions/debugsession_1/attachments/' + metadata.file_id
    assert await cache.async_client.zscore('attachments:expiry', metadata.object_key) is None


@pytest.mark.asyncio
async def test_upload_rejects_invalid_text_before_storage(cache: RedisClient) -> None:
    storage = FakeStorage()
    with pytest.raises(Exception, match='UTF-8'):
        await AttachmentService(storage, cache).aupload(
            owner_id='user_1',
            agent_id='agent_1',
            session_id='session_1',
            filename='report.txt',
            content=b'\xff',
        )
    assert storage.objects == {}


@pytest.mark.asyncio
async def test_s3_write_failure_leaves_no_redis_metadata(cache: RedisClient) -> None:
    storage = FakeStorage()
    storage.fail_write = True
    with pytest.raises(OSError, match='storage unavailable'):
        await AttachmentService(storage, cache).aupload(
            owner_id='user_1',
            agent_id='agent_1',
            session_id='session_1',
            filename='report.txt',
            content=b'hello',
        )
    assert await cache.async_client.keys('attachments:metadata:*') == []


@pytest.mark.asyncio
async def test_attachment_content_checks_owner_agent_and_session(cache: RedisClient) -> None:
    storage = FakeStorage()
    metadata = await AttachmentService(storage, cache).aupload(
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
        filename='report.txt',
        content=b'hello',
    )
    with pytest.raises(Exception, match='attachment not found'):
        await AttachmentService(storage, cache).aget_content(
            metadata.file_id,
            owner_id='user_2',
            agent_id='agent_1',
            session_id='session_1',
        )


@pytest.mark.asyncio
async def test_execution_resolves_files_in_input_order(cache: RedisClient) -> None:
    storage = FakeStorage()
    first = await AttachmentService(storage, cache).aupload(
        owner_id='user_1', agent_id='agent_1', session_id='session_1',
        filename='note.txt', content=b'note',
    )
    second = await AttachmentService(storage, cache).aupload(
        owner_id='user_1', agent_id='agent_1', session_id='session_1',
        filename='chart.png', content=valid_png(),
    )
    resolved = await AttachmentService(storage, cache).aget_for_execution(
        [first.file_id, second.file_id],
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
    )
    assert [item[0].file_id for item in resolved] == [first.file_id, second.file_id]
    assert [item[3] for item in resolved] == ['text/plain', 'image/png']
    assert len(storage.objects) == 2


@pytest.mark.asyncio
async def test_debug_turn_attachment_resolves_cached_markdown_text(cache: RedisClient) -> None:
    storage = FakeStorage()
    metadata = await AttachmentService(storage, cache).aupload(
        owner_id='user_1',
        agent_id='agent_1',
        session_id='debugsession_1',
        filename='notes.md',
        content=b'# Findings\nText from the report.',
        mode=AttachmentStorageMode.DEBUG,
    )
    entry = {
        **metadata.turn_dict(block_index=1),
    }

    resolved = await PublicAttachmentsCapability.resolve_turn_attachments(
        storage,
        entries=[entry],
        owner_id='user_1',
        agent_id='agent_1',
        session_id='debugsession_1',
        mode=AttachmentStorageMode.DEBUG,
    )

    assert resolved[0][2] == b'# Findings\nText from the report.'
    assert resolved[0][3] == '# Findings\nText from the report.'
    assert resolved[0][1].extracted_text == '# Findings\nText from the report.'


@pytest.mark.asyncio
async def test_attachment_resolver_enforces_session_namespace(cache: RedisClient) -> None:
    storage = FakeStorage()
    entry = {
        'file_id': 'file_1',
        'owner_id': 'user_1',
        'agent_id': 'agent_1',
        'session_id': 'session_1',
        'filename': 'note.png',
        'mime_type': 'image/png',
        'size': 1,
        'object_key': 'debug-sessions/session_1/attachments/file_1',
    }
    storage.objects[entry['object_key']] = b'1'
    resolved = await PublicAttachmentsCapability.resolve_turn_attachments(
        storage,
        entries=[entry],
        owner_id='user_1',
        agent_id='agent_1',
        session_id='session_1',
        mode=AttachmentStorageMode.DEBUG,
    )
    assert resolved[0][2] == b'1'

    with pytest.raises(ValueError, match='object key is invalid'):
        await PublicAttachmentsCapability.resolve_turn_attachments(
            storage,
            entries=[entry],
            owner_id='user_1',
            agent_id='agent_1',
            session_id='session_1',
        )
