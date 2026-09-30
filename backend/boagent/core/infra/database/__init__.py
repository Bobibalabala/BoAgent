"""关系库连接与事务边界。

对外导出：
- DatabaseManager: 数据库引擎和连接池管理（同时支持同步和异步）
  - startup() / astartup()
  - shutdown() / ashutdown()
  - create_session() / acreate_session()
  - get_engine() / aget_engine()
- UnitOfWork: 工作单元，管理事务边界（同时支持同步和异步）
  - with UnitOfWork() / async with UnitOfWork()
  - commit() / acommit()
  - rollback() / arollback()
- BaseRepository: 仓储基类，提供标准 CRUD 操作（同时支持同步和异步）
  - get_by_id() / aget_by_id()
  - save() / asave()
  - delete() / adelete()
  - list_all() / alist_all()
  - count() / acount()
  - 等等

异步方法以 'a' 开头命名。
"""

from boagent.core.infra.database.base import Base
from boagent.core.infra.database.repository import BaseRepository
from boagent.core.infra.database.session import DatabaseManager
from boagent.core.infra.database.unit_of_work import UnitOfWork

__all__ = [
    'Base',
    "DatabaseManager",
    "UnitOfWork",
    "BaseRepository",
]
