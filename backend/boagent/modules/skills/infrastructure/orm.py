"""Skill 表 ORM 映射。"""

from typing import Any

from sqlalchemy import BigInteger
from sqlalchemy import Boolean
from sqlalchemy import JSON
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.infra.database import Base
from boagent.modules.skills.domain.models import SkillStatus


class SkillORM(Base):
    """映射单版本 Skill 资源。"""

    __tablename__ = 'boagent_skills'

    skill_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default='0',
        nullable=False,
    )
    status: Mapped[int] = mapped_column(
        SmallInteger,
        default=SkillStatus.READY.value,
        server_default=str(SkillStatus.READY.value),
        nullable=False,
    )
    files: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)


__all__ = ['SkillORM']
