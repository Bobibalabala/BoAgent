"""Turn 请求、事件信封和 SSE 编码。"""

import json
from datetime import datetime
from datetime import timezone
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class TurnRequest(BaseModel):
    """单轮 Agent 请求。"""

    model_config = ConfigDict(extra='forbid')

    message: str = Field(min_length=1)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    version: str | None = Field(default=None, pattern='^(draft|published)$')
    turn_id: str | None = Field(default=None, min_length=1, max_length=128)


class TurnEventEnvelope(BaseModel):
    """发送给客户端的 SSE 事件信封。"""

    schema_version: int = 1
    event_id: str
    run_id: str
    session_id: str
    seq: int
    kind: str
    data: dict[str, Any]
    timestamp: str


def encode_sse(
    *,
    event: TurnEventEnvelope,
) -> str:
    """将事件编码为标准 SSE 文本。"""
    payload = json.dumps(
        event.model_dump(),
        ensure_ascii=False,
        separators=(',', ':'),
        default=_json_default,
    )
    return f'event: turn.chunk\nid: {event.event_id}\ndata: {payload}\n\n'


def now_timestamp() -> str:
    """返回 UTC 毫秒时间戳。"""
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
