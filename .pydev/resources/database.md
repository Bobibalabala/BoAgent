# 数据库资源

> 自动生成于 2026-09-21

## 核心类

### DatabaseManager

**位置**: `boagent.core.infra.database.DatabaseManager`

数据库引擎和连接池管理，同时支持同步和异步。

```python
from boagent.core.infra.database import DatabaseManager

# 初始化（应用启动时）
db = DatabaseManager()
await db.astartup()  # 异步（推荐）
# 或
db.startup()  # 同步

# 创建会话
async with db.acreate_session() as session:
    # 使用 session
    pass

# 获取引擎
engine = await db.aget_engine()  # 异步
# 或
engine = db.get_engine()  # 同步

# 关闭（应用关闭时）
await db.ashutdown()
```

### UnitOfWork

**位置**: `boagent.core.infra.database.UnitOfWork`

工作单元模式，管理事务边界。

```python
from boagent.core.infra.database import UnitOfWork

# 异步（推荐）
async with UnitOfWork() as uow:
    # 多个仓储操作
    await repo1.asave(entity1)
    await repo2.asave(entity2)
    # 自动提交，出错自动回滚

# 同步
with UnitOfWork() as uow:
    repo1.save(entity1)
    repo2.save(entity2)
```

### BaseRepository

**位置**: `boagent.core.infra.database.BaseRepository`

仓储基类，提供标准 CRUD 操作。

```python
from boagent.core.infra.database import BaseRepository
from sqlalchemy.orm import Session

class UserRepository(BaseRepository[UserORM]):
    def __init__(self, session: Session):
        super().__init__(UserORM, session)

# 使用
repo = UserRepository(session)

# 异步方法（推荐）
user = await repo.aget_by_id("user_id")
await repo.asave(user)
await repo.adelete(user)
users = await repo.alist_all()
count = await repo.acount()

# 同步方法
user = repo.get_by_id("user_id")
repo.save(user)
repo.delete(user)
users = repo.list_all()
count = repo.count()
```

## 使用规范

### 1. 推荐使用异步方法

FastAPI 是异步框架，使用异步方法避免阻塞事件循环：

```python
# ✓ 推荐
async def get_user(user_id: str) -> User:
    async with UnitOfWork() as uow:
        repo = UserRepository(uow.session)
        return await repo.aget_by_id(user_id)

# ✗ 不推荐（阻塞）
def get_user(user_id: str) -> User:
    with UnitOfWork() as uow:
        repo = UserRepository(uow.session)
        return repo.get_by_id(user_id)
```

### 2. 仓储只操作单表

仓储继承 `BaseRepository`，只负责单表 CRUD，不调用 `commit()`：

```python
class UserRepository(BaseRepository[UserORM]):
    async def find_by_email(self, email: str) -> UserORM | None:
        stmt = select(UserORM).where(UserORM.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    # 不要在这里 commit()
```

### 3. Service 层组合仓储

多表操作在 Service 层组合多个仓储，使用 `UnitOfWork`：

```python
class UserService:
    async def create_user_with_profile(self, data: dict) -> User:
        async with UnitOfWork() as uow:
            user_repo = UserRepository(uow.session)
            profile_repo = ProfileRepository(uow.session)
            
            user = UserORM(**data)
            await user_repo.asave(user)
            
            profile = ProfileORM(user_id=user.id)
            await profile_repo.asave(profile)
            
            # UnitOfWork 自动 commit
            return user
```

### 4. 只读查询可以跨表

只读查询可以直接 JOIN：

```python
async def get_user_with_posts(self, user_id: str):
    stmt = (
        select(UserORM)
        .options(joinedload(UserORM.posts))
        .where(UserORM.id == user_id)
    )
    result = await self.session.execute(stmt)
    return result.scalar_one_or_none()
```

## 详细文档

完整设计文档：`backend/boagent/core/infra/database/database.md`
