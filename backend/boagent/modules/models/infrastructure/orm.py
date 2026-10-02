"""模型目录 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.common.ids import new_id
from boagent.core.infra.database import Base


class ModelORM(Base):
    """映射平台模型目录及最近一次探测结果。"""

    __tablename__ = 'boagent_models'

    model_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('model'),
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model_kind: Mapped[str] = mapped_column(
        String(20),
        default='chat',
        server_default='chat',
        nullable=False,
    )
    base_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_alias: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    api_key_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[int] = mapped_column(
        SmallInteger,
        default=0,
        server_default='0',
        nullable=False,
    )
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    probe_status: Mapped[str] = mapped_column(
        String(20),
        default='unknown',
        server_default='unknown',
        nullable=False,
    )
    probe_result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    confirmed_capabilities: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    last_probe_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    last_probe_error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
