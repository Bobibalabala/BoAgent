"""工具目录 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import CheckConstraint
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.infra.database import Base


class ToolORM(Base):
    """映射平台内置和自定义 HTTP 工具目录。"""

    __tablename__ = 'boagent_tools'
    __table_args__ = (
        CheckConstraint(
            "tool_type IN ('builtin', 'http')",
            name='ck_boagent_tools_type',
        ),
    )

    tool_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tool_type: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    input_schema: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    enabled: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    implementation_available: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    version: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    created_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


__all__ = ['ToolORM']
