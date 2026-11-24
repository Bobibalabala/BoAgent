"""Session 与 Turn 的数据库映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.common.ids import new_id
from boagent.core.infra.database import Base


class SessionORM(Base):
    """映射已发布 Agent 的持久化对话 Session。"""

    __tablename__ = 'boagent_sessions'
    __table_args__ = (
        Index('idx_boagent_sessions_owner_updated', 'owner_id', 'updated_at'),
        Index('idx_boagent_sessions_agent_owner', 'agent_id', 'owner_id'),
    )

    session_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('session'),
    )
    owner_id: Mapped[str] = mapped_column(String(32), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    last_turn_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class TurnORM(Base):
    """映射 Session 中一轮已发布 Agent 执行。"""

    __tablename__ = 'boagent_turns'
    __table_args__ = (
        UniqueConstraint(
            'session_id',
            'turn_index',
            name='uq_boagent_turns_session_index',
        ),
        Index('idx_boagent_turns_session_index', 'session_id', 'turn_index'),
        Index('idx_boagent_turns_session_status', 'session_id', 'status'),
        Index('idx_boagent_turns_session_turn', 'session_id', 'turn_id'),
    )

    turn_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('turn'),
    )
    session_id: Mapped[str] = mapped_column(String(32), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(32), nullable=False)
    agent_version_id: Mapped[str] = mapped_column(String(32), nullable=False)
    turn_index: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    query: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    attachments: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    assets: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    usage: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    started_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    completed_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
