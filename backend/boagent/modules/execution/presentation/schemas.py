"""Turn request, event envelope, and SSE encoding schemas."""

import json
from datetime import datetime
from datetime import timezone
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import model_validator


class WorkspaceFileSchema(BaseModel):
    """Safe workspace file metadata returned to the frontend."""

    path: str
    name: str
    size: int
    media_type: str
    modified_at: int


class WorkspaceFilesResponse(BaseModel):
    """Safe workspace file listing response."""

    files: list[WorkspaceFileSchema]


class TurnBlock(BaseModel):
    """Ordered text or uploaded-attachment reference in a turn."""

    model_config = ConfigDict(extra='forbid')

    type: str = Field(pattern='^(text|file|image)$')
    text: str | None = None
    file_id: str | None = None

    @model_validator(mode='after')
    def validate_payload(self) -> 'TurnBlock':
        if self.type == 'text' and (self.text is None or self.file_id is not None):
            raise ValueError('text block requires text only')
        if self.type in {'file', 'image'} and (not self.file_id or self.text is not None):
            raise ValueError('attachment block requires file_id only')
        return self


class TurnRequest(BaseModel):
    """Single Agent turn request."""

    model_config = ConfigDict(extra='forbid')

    message: str | None = Field(default=None, min_length=1)
    blocks: list[TurnBlock] | None = Field(default=None, min_length=1)
    attachment_ids: list[str] = Field(default_factory=list, max_length=5)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    version: str | None = Field(default=None, pattern='^published$')
    turn_id: str | None = Field(default=None, min_length=1, max_length=128)

    @model_validator(mode='after')
    def validate_input(self) -> 'TurnRequest':
        if self.blocks is None:
            if self.message is None:
                raise ValueError('message or blocks is required')
            if len(set(self.attachment_ids)) != len(self.attachment_ids):
                raise ValueError('attachment IDs must be unique')
            return self
        attachment_ids = [
            block.file_id
            for block in self.blocks
            if block.type in {'file', 'image'}
        ]
        if len(set(attachment_ids)) != len(attachment_ids):
            raise ValueError('attachment IDs must be unique')
        if self.message is not None or self.attachment_ids:
            raise ValueError('blocks cannot be combined with message or attachment_ids')
        if sum(block.type in {'file', 'image'} for block in self.blocks) > 5:
            raise ValueError('at most five attachment blocks are allowed')
        return self

    def normalized_blocks(self) -> list[dict[str, str]]:
        """Return ordered text and server-authoritative file ID blocks."""
        if self.blocks is not None:
            return [
                block.model_dump(exclude_none=True)
                for block in self.blocks
            ]
        return [
            *([{'type': 'text', 'text': self.message}] if self.message else []),
            *[{'type': 'file', 'file_id': file_id} for file_id in self.attachment_ids],
        ]

    def ordered_attachment_ids(self) -> list[str]:
        """Extract attachment references in request block order."""
        return [
            str(block['file_id'])
            for block in self.normalized_blocks()
            if block['type'] in {'file', 'image'}
        ]

    def attachment_positions(self) -> list[tuple[str, int]]:
        """Return attachment IDs with their original request block indexes."""
        return [
            (str(block['file_id']), index)
            for index, block in enumerate(self.normalized_blocks())
            if block['type'] in {'file', 'image'}
        ]

    def text_content(self) -> str:
        """Join text blocks for titles and legacy logging fields."""
        return ''.join(
            block.get('text', '')
            for block in self.normalized_blocks()
            if block['type'] == 'text'
        )


class TurnEventEnvelope(BaseModel):
    """SSE event envelope sent to clients."""

    event_id: str
    turn_id: str
    session_id: str
    event_seq: int
    kind: str
    data: dict[str, Any]
    timestamp: str


def encode_sse(
    *,
    event: TurnEventEnvelope,
) -> str:
    """Encode a turn event as standard SSE text."""
    payload = json.dumps(
        event.model_dump(),
        ensure_ascii=False,
        separators=(',', ':'),
        default=_json_default,
    )
    return f'event: turn.chunk\nid: {event.event_id}\ndata: {payload}\n\n'


def now_timestamp() -> str:
    """Return a UTC millisecond timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def _json_default(value: Any) -> Any:
    if hasattr(value, '__dict__'):
        return value.__dict__
    if hasattr(value, 'name') and hasattr(value, 'arguments'):
        return {
            'name': value.name,
            'arguments': dict(value.arguments),
            'call_id': value.call_id,
        }
    return str(value)
