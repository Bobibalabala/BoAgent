"""Session HTTP 请求与响应模型。"""

from typing import Any

from pydantic import BaseModel


class SessionResponse(BaseModel):
    """Session 列表项。"""

    session_id: str
    agent_id: str
    agent_name: str | None = None
    title: str | None
    turn_count: int | None = None
    created_at: int
    updated_at: int
    last_turn_at: int | None


class TurnResponse(BaseModel):
    """Session 中的一轮对话。"""

    turn_id: str
    agent_id: str
    agent_version_id: str
    turn_index: int
    status: str
    query: dict[str, Any]
    attachments: list[dict[str, Any]] | None = None
    assets: list[dict[str, Any]] | None = None
    answer: dict[str, Any] | None
    usage: dict[str, Any] | None
    error_code: str | None
    error_message: str | None
    started_at: int
    completed_at: int | None


class SessionDetailResponse(SessionResponse):
    """Session 详情及分页 Turn。"""

    turns: list[TurnResponse]
    turn_total: int
