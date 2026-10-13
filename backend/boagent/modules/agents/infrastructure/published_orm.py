"""Agent 已发布版本 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.common.ids import new_id
from boagent.core.infra.database import Base


class AgentPublishedORM(Base):
    """映射 Agent 不可变的已发布配置快照。"""

    __tablename__ = 'boagent_agent_published'

    version_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('agent_version'),
    )
    agent_id: Mapped[str] = mapped_column(String(32), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    release_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    published_by: Mapped[str] = mapped_column(String(32), nullable=False)
    published_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
