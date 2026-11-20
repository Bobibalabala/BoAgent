"""Attachment domain rules and S3 object key generation."""

from enum import StrEnum


class AttachmentStorageMode(StrEnum):
    """Select the owned S3 namespace for an attachment."""

    PUBLISHED = 'published'
    DEBUG = 'debug'


def build_attachment_object_key(
    session_id: str,
    file_id: str,
    *,
    mode: AttachmentStorageMode = AttachmentStorageMode.PUBLISHED,
) -> str:
    """Build a stable object key in the selected session namespace."""
    if not session_id or '/' in session_id or not file_id or '/' in file_id:
        raise ValueError('invalid attachment identity')
    prefix = 'debug-sessions' if mode is AttachmentStorageMode.DEBUG else 'sessions'
    return f'{prefix}/{session_id}/attachments/{file_id}'


__all__ = ['AttachmentStorageMode', 'build_attachment_object_key']
