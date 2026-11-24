"""Redis-backed attachment metadata and private S3 access."""

from collections.abc import Sequence
from dataclasses import dataclass
import json
from typing import Any

from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import BadRequestError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.infra.cache import RedisClient
from boagent.core.infra.storage import S3Client
from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.attachments.domain.models import build_attachment_object_key
from boagent.modules.attachments.domain.validator import MAX_FILE_BYTES
from boagent.modules.attachments.domain.validator import MAX_REQUEST_FILES
from boagent.modules.attachments.domain.validator import ValidatedAttachment
from boagent.modules.attachments.domain.validator import validate_attachment

_ATTACHMENT_NOT_FOUND = 40460
_PENDING_TTL_SECONDS = 24 * 60 * 60
_METADATA_PREFIX = 'attachments:metadata:'


@dataclass(frozen=True, slots=True)
class AttachmentMetadata:
    """Validated attachment metadata, including its private object key."""

    file_id: str
    session_id: str
    owner_id: str
    agent_id: str
    filename: str
    mime_type: str
    size: int
    object_key: str
    extracted_text: str | None

    def public_dict(self) -> dict[str, str | int]:
        """Return display fields without the private object key."""
        return {
            'file_id': self.file_id,
            'session_id': self.session_id,
            'filename': self.filename,
            'mime_type': self.mime_type,
            'size': self.size,
        }

    def turn_dict(self, *, block_index: int) -> dict[str, str | int]:
        """Return the metadata snapshot persisted on one formal Turn."""
        return {
            **self.public_dict(),
            'owner_id': self.owner_id,
            'agent_id': self.agent_id,
            'object_key': self.object_key,
            'block_index': block_index,
        }


class AttachmentService:
    """Coordinate bounded file validation, Redis metadata, and S3 objects."""

    def __init__(self, storage: S3Client, cache: RedisClient | None = None) -> None:
        self._storage = storage
        self._cache = cache or RedisClient()

    async def aupload(
        self,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        filename: str,
        content: bytes,
        ttl_seconds: int = _PENDING_TTL_SECONDS,
        mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
    ) -> AttachmentMetadata:
        """Validate and upload a pending file object."""
        if not owner_id or not agent_id or not session_id:
            raise BadRequestError('attachment session is invalid', code=40060)
        if len(content) > MAX_FILE_BYTES:
            raise BadRequestError('attachment too large', code=40061)
        try:
            validated = validate_attachment(filename, content)
        except ValueError as exc:
            raise BadRequestError(str(exc), code=40061) from exc
        file_id = new_id('file')
        object_key = build_attachment_object_key(session_id, file_id, mode=mode)
        metadata = AttachmentMetadata(
            file_id=file_id,
            session_id=session_id,
            owner_id=owner_id,
            agent_id=agent_id,
            filename=validated.filename,
            mime_type=validated.mime_type,
            size=validated.size,
            object_key=object_key,
            extracted_text=validated.extracted_text,
        )
        await self._storage.aput(object_key, content, validated.mime_type)
        try:
            await self._cache.aset(
                _metadata_key(file_id),
                json.dumps(_serialize_metadata(metadata), ensure_ascii=False),
                ex=ttl_seconds,
            )
        except Exception:
            await self._storage.adelete(object_key)
            raise
        return metadata

    async def aupload_generated(
        self,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
        content: bytes,
        mime_type: str,
        ttl_seconds: int = _PENDING_TTL_SECONDS,
        mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
    ) -> AttachmentMetadata:
        """保存受信任的模型生成图片为 pending 附件。"""
        filename = {
            'image/png': 'generated.png',
            'image/jpeg': 'generated.jpg',
            'image/webp': 'generated.webp',
        }.get(mime_type)
        if filename is None:
            raise BadRequestError('generated image format is unsupported', code=40061)
        return await self.aupload(
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
            filename=filename,
            content=content,
            ttl_seconds=ttl_seconds,
            mode=mode,
        )

    async def aget_private_object(self, object_key: str) -> bytes:
        """读取已完成业务鉴权后的私有对象。"""
        return await self._storage.aget(object_key)

    async def aget_metadata_batch(
        self,
        file_ids: Sequence[str],
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> list[AttachmentMetadata]:
        """Resolve Redis-pending metadata in caller order."""
        if len(file_ids) > MAX_REQUEST_FILES or len(set(file_ids)) != len(file_ids):
            raise BadRequestError('invalid attachment list', code=40062)
        return [
            await self.aget_metadata(
                file_id,
                owner_id=owner_id,
                agent_id=agent_id,
                session_id=session_id,
            )
            for file_id in file_ids
        ]

    async def aget_metadata(
        self,
        file_id: str,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> AttachmentMetadata:
        """Read pending metadata from Redis after validating its scope."""
        raw = await self._cache.aget(_metadata_key(file_id))
        if not isinstance(raw, str):
            raise NotFoundError('attachment not found', code=_ATTACHMENT_NOT_FOUND)
        metadata = _deserialize_metadata(raw)
        if (
            metadata.owner_id != owner_id
            or metadata.agent_id != agent_id
            or metadata.session_id != session_id
        ):
            raise NotFoundError('attachment not found', code=_ATTACHMENT_NOT_FOUND)
        return metadata

    async def aget_content(
        self,
        file_id: str,
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> tuple[AttachmentMetadata, bytes]:
        """Read an authorized private object."""
        metadata = await self.aget_metadata(
            file_id,
            owner_id=owner_id,
            agent_id=agent_id,
            session_id=session_id,
        )
        return metadata, await self._storage.aget(metadata.object_key)

    async def aget_for_execution(
        self,
        file_ids: Sequence[str],
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> list[tuple[AttachmentMetadata, bytes, str | None, str]]:
        """Resolve ordered pending files for a new turn."""
        if len(file_ids) > MAX_REQUEST_FILES or len(set(file_ids)) != len(file_ids):
            raise BadRequestError('invalid attachment list', code=40062)
        output: list[tuple[AttachmentMetadata, bytes, str | None, str]] = []
        for file_id in file_ids:
            metadata = await self.aget_metadata(
                file_id,
                owner_id=owner_id,
                agent_id=agent_id,
                session_id=session_id,
            )
            content = await self._storage.aget(metadata.object_key)
            output.append((metadata, content, metadata.extracted_text, metadata.mime_type))
        return output

    async def aget_formal_snapshot_content(
        self,
        entry: dict[str, Any],
        *,
        owner_id: str,
        agent_id: str,
        session_id: str,
    ) -> bytes:
        """Read a private object from a validated formal Turn snapshot."""
        if (
            entry.get('owner_id') != owner_id
            or entry.get('agent_id') != agent_id
            or entry.get('session_id') != session_id
            or entry.get('object_key') != build_attachment_object_key(
                session_id,
                str(entry.get('file_id', '')),
            )
        ):
            raise NotFoundError('attachment not found', code=_ATTACHMENT_NOT_FOUND)
        return await self._storage.aget(str(entry['object_key']))


def _metadata_key(file_id: str) -> str:
    return f'{_METADATA_PREFIX}{file_id}'


def _serialize_metadata(metadata: AttachmentMetadata) -> dict[str, str | int | None]:
    return {
        'file_id': metadata.file_id,
        'session_id': metadata.session_id,
        'owner_id': metadata.owner_id,
        'agent_id': metadata.agent_id,
        'filename': metadata.filename,
        'mime_type': metadata.mime_type,
        'size': metadata.size,
        'object_key': metadata.object_key,
        'extracted_text': metadata.extracted_text,
    }


def _deserialize_metadata(raw: str) -> AttachmentMetadata:
    value = json.loads(raw)
    return AttachmentMetadata(**value)


__all__ = ['AttachmentMetadata', 'AttachmentService']
