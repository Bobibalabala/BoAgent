"""用户账号 ORM 映射。"""

from sqlalchemy import BigInteger
from sqlalchemy import SmallInteger
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from boagent.core.common.ids import new_id
from boagent.core.infra.database import Base


class UserORM(Base):
    """映射本地账号及认证资料。"""

    __tablename__ = 'boagent_users'

    user_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: new_id('user'),
    )
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nickname: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(
        String(30),
        default='user',
        server_default='user',
        nullable=False,
    )
    status: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default='1',
        nullable=False,
    )
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    deleted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
