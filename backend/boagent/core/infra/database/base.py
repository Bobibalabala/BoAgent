"""共享 SQLAlchemy ORM 元数据基类。"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """为各业务模块 ORM 提供统一 metadata。"""
