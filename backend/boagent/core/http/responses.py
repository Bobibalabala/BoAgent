"""成功与分页响应包装。"""

from datetime import datetime
from datetime import timezone
from typing import Any

from fastapi import Request
from pydantic import BaseModel


class Envelope(BaseModel):
    """Uniform HTTP JSON envelope."""

    code: int
    message: str
    request_id: str
    data: Any
    timestamp: str


def ok(
    request: Request,
    data: Any = None,
    message: str = 'ok',
) -> Envelope:
    """Wrap a successful payload.

    :param data: Business body placed in the envelope.
    :return: Envelope with ``code`` 0.
    """
    return _envelope(
        request,
        code=0,
        message=message,
        data=data,
    )


def page(
    request: Request,
    items: list[Any],
    total: int,
    message: str = 'ok',
) -> Envelope:
    """Wrap a paginated list.

    :param items: Page of records.
    :param total: Total matching count, not the page length.
    :return: Envelope whose ``data`` is ``{items, total}``.
    """
    return _envelope(
        request,
        code=0,
        message=message,
        data={
            'items': items,
            'total': total,
        },
    )


def error_envelope(
    request: Request,
    code: int,
    message: str,
) -> Envelope:
    """Build a failure envelope with ``data`` null.

    :param code: Envelope business code.
    :param message: Short client-facing sentence.
    """
    return _envelope(
        request,
        code=code,
        message=message,
        data=None,
    )


def _envelope(
    request: Request,
    *,
    code: int,
    message: str,
    data: Any,
) -> Envelope:
    return Envelope(
        code=code,
        message=message,
        request_id=_request_id(request),
        data=data,
        timestamp=_timestamp(),
    )


def _request_id(request: Request) -> str:
    value = getattr(request.state, 'request_id', None)
    if value:
        return str(value)
    return '-'


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
