"""Agent 编辑态 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.common.ids import new_id
from boagent.core.infra.database import Base


class AgentORM(Base):
    """映射用户 Agent 的可编辑配置。"""

    __tablename__ = 'boagent_agents'

    agent_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('agent'),
    )
    owner_id: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default='draft',
        server_default='draft',
        nullable=False,
    )
    enabled: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    workspace_enabled: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    agent_type: Mapped[str] = mapped_column(
        String(20),
        default='react',
        server_default='react',
        nullable=False,
    )
    model_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    model_config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    agent_config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    published_version: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )
    prompt: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=lambda: {'system': None, 'developer': None},
        nullable=False,
    )
    tool_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    mcp_bindings: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    mcp_ids: Mapped[list[str] | None] = mapped_column(JSON, default=list, nullable=True)
    skill_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
