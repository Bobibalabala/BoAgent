"""Public attachment capability for other business modules."""

from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any

from boagent.core.infra.cache import RedisClient
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.storage import S3Client
from boagent.modules.attachments.application.service import AttachmentMetadata
from boagent.modules.attachments.application.service import AttachmentService
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.attachments.domain.models import build_attachment_object_key


class PublicAttachmentsCapability:
    """Expose private S3 and Redis attachment operations."""

    @classmethod
    async def upload(
        cls,
        storage: S3Client,
        cache: RedisClient,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        filename: str,
        content: bytes,
        ttl_seconds: int,
        mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
    ) -> AttachmentMetadata:
        """Upload an original and cache pending metadata."""
        return await AttachmentService(storage, cache).aupload(
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
            filename=filename,
            content=content,
            ttl_seconds=ttl_seconds,
            mode=mode,
        )

    @classmethod
    async def upload_generated(
        cls,
        storage: S3Client,
        cache: RedisClient,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        content: bytes,
        mime_type: str,
        ttl_seconds: int,
        mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
    ) -> AttachmentMetadata:
        """保存受信任的模型生成图片并缓存 pending 元数据。"""
        return await AttachmentService(storage, cache).aupload_generated(
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
            content=content,
            mime_type=mime_type,
            ttl_seconds=ttl_seconds,
            mode=mode,
        )

    @classmethod
    async def get_content(
        cls,
        storage: S3Client,
        cache: RedisClient,
        file_id: str,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> tuple[AttachmentMetadata, bytes]:
        """Read an authorized object addressed by a pending Redis record."""
        return await AttachmentService(storage, cache).aget_content(
            file_id,
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
        )

    @classmethod
    async def get_for_execution(
        cls,
        storage: S3Client,
        file_ids: Sequence[str],
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> list[tuple[AttachmentMetadata, bytes, str | None, str]]:
        """Resolve ordered pending attachment content."""
        return await AttachmentService(storage, RedisClient()).aget_for_execution(
            file_ids,
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
        )

    @classmethod
    async def get_pending_metadata(
        cls,
        storage: S3Client,
        file_ids: Sequence[str],
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> list[AttachmentMetadata]:
        """Resolve pending file metadata from Redis in caller order."""
        return await AttachmentService(storage, RedisClient()).aget_metadata_batch(
            file_ids,
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
        )

    @classmethod
    async def get_formal_snapshot_content(
        cls,
        storage: S3Client,
        *,
        entry: Mapping[str, Any],
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> bytes:
        """Read an object from an owner-scoped, persisted Turn attachment snapshot."""
        if (
            entry.get('owner_id') != owner_id
            or entry.get('agent_id') != agent_id
            or entry.get('session_id') != session_id
            or entry.get('object_key') != build_attachment_object_key(
                session_id,
                str(entry.get('file_id', '')),
                mode=(
                    AttachmentStorageMode.DEBUG
                    if str(entry.get('object_key', '')).startswith('debug-sessions/')
                    else AttachmentStorageMode.PUBLISHED
                ),
            )
        ):
            raise NotFoundError('attachment not found', code=40460)
        return await storage.aget(str(entry['object_key']))

    @classmethod
    async def resolve_turn_attachments(
        cls,
        storage: S3Client,
        *,
        entries: Sequence[Mapping[str, Any]],
        owner_id: str,
        agent_id: str,
        session_id: str,
        mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
    ) -> list[tuple[int, AttachmentMetadata, bytes, str | None, str]]:
        """Resolve attachment snapshots from the selected session namespace."""
        output: list[tuple[int, AttachmentMetadata, bytes, str | None, str]] = []
        for entry in entries:
            if (
                entry.get('owner_id') != owner_id
                or entry.get('agent_id') != agent_id
                or entry.get('session_id') != session_id
            ):
                raise ValueError('turn attachment scope is invalid')
            object_key = str(entry['object_key'])
            if object_key != build_attachment_object_key(
                session_id,
                str(entry['file_id']),
                mode=mode,
            ):
                raise ValueError('turn attachment object key is invalid')
            metadata = AttachmentMetadata(
                file_id=str(entry['file_id']),
                session_id=session_id,
                owner_id=owner_id,
                agent_id=agent_id,
                filename=str(entry['filename']),
                mime_type=str(entry['mime_type']),
                size=int(entry['size']),
                object_key=str(entry['object_key']),
                extracted_text=None,
            )
            content = await storage.aget(metadata.object_key)
            extracted_text = None
            if not metadata.mime_type.startswith('image/'):
                cached_metadata = await AttachmentService(storage).aget_metadata(
                    metadata.file_id,
                    owner_id=owner_id,
                    agent_id=agent_id,
                    session_id=session_id,
                )
                extracted_text = cached_metadata.extracted_text
                metadata = AttachmentMetadata(
                    file_id=metadata.file_id,
                    session_id=metadata.session_id,
                    owner_id=metadata.owner_id,
                    agent_id=metadata.agent_id,
                    filename=metadata.filename,
                    mime_type=metadata.mime_type,
                    size=metadata.size,
                    object_key=metadata.object_key,
                    extracted_text=extracted_text,
                )
            output.append((
                int(entry.get('block_index', 0)),
                metadata,
                content,
                extracted_text,
                metadata.mime_type,
            ))
        return output

__all__ = ['PublicAttachmentsCapability']
