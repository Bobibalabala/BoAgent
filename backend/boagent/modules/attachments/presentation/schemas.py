"""Attachment HTTP request and response schemas."""

from pydantic import BaseModel


class AttachmentResponse(BaseModel):
    """Safe attachment metadata returned to clients."""

    file_id: str
    session_id: str
    filename: str
    mime_type: str
    size: int


__all__ = ['AttachmentResponse']
