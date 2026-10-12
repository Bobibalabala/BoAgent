"""MCP 连接目录 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import CheckConstraint
from sqlalchemy import Float
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.infra.database import Base


class MCPORM(Base):
    """映射一个可重建的 MCP 连接配置。"""

    __tablename__ = 'boagent_mcps'
    __table_args__ = (
        CheckConstraint(
            "transport IN ('sse', 'streamable_http', 'stdio')",
            name='ck_boagent_mcps_transport',
        ),
    )

    mcp_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    tool_namespace: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    transport: Mapped[str] = mapped_column(String(20), nullable=False)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    command: Mapped[str | None] = mapped_column(String(512), nullable=True)
    args: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    env: Mapped[dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)
    cwd: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    headers: Mapped[dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)
    auth_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    timeout: Mapped[float] = mapped_column(Float, default=30.0, server_default='30', nullable=False)
    enabled: Mapped[int] = mapped_column(SmallInteger, default=1, server_default='1', nullable=False)
    latest_discovery: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


__all__ = ['MCPORM']
