# 开发最佳实践

> 自动生成于 2026-09-21，从项目规则文档提取

## 导入规范

### ✓ 使用绝对导入

```python
from boagent.core.infra.database import DatabaseManager
from boagent.core.infra.cache import RedisClient
from boagent.modules.shared import PublicAgentCapability
```

### ✗ 不要使用相对导入

```python
from . import module          # ✗
from .. import parent         # ✗
from .submodule import Item   # ✗
```

## 数据库操作

### ✓ 推荐：异步 + UnitOfWork

```python
async def create_user(data: dict) -> User:
    async with UnitOfWork() as uow:
        repo = UserRepository(uow.session)
        user = UserORM(**data)
        await repo.asave(user)
        # UnitOfWork 自动 commit
        return user
```

### ✗ 不推荐：同步操作

```python
def create_user(data: dict) -> User:  # 阻塞 FastAPI 事件循环
    with UnitOfWork() as uow:
        repo = UserRepository(uow.session)
        user = UserORM(**data)
        repo.save(user)
        return user
```

### ✓ 仓储只操作单表

```python
class UserRepository(BaseRepository[UserORM]):
    async def find_by_email(self, email: str) -> UserORM | None:
        stmt = select(UserORM).where(UserORM.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    # 不要在这里 commit()
```

### ✓ Service 层组合多表

```python
class UserService:
    async def create_user_with_profile(self, data: dict):
        async with UnitOfWork() as uow:
            user_repo = UserRepository(uow.session)
            profile_repo = ProfileRepository(uow.session)
            
            user = UserORM(**data)
            await user_repo.asave(user)
            
            profile = ProfileORM(user_id=user.id)
            await profile_repo.asave(profile)
            
            return user
```

## 缓存使用

### ✓ 推荐：异步操作

```python
async def get_user_cached(user_id: str):
    cache = RedisClient()
    
    # 尝试从缓存获取
    cached = await cache.aget(f"user:{user_id}")
    if cached:
        return cached
    
    # 缓存未命中，从数据库查询
    user = await fetch_from_db(user_id)
    
    # 写入缓存
    await cache.aset(f"user:{user_id}", user, ex=3600)
    return user
```

### ✓ 使用命名空间

```python
# 用户相关
await cache.aset(f"user:{user_id}:profile", data)
await cache.aset(f"user:{user_id}:settings", data)

# 会话相关
await cache.aset(f"session:{token}", data)

# 统计数据
await cache.aincr(f"stats:{date}:visits")
```

## 模块设计

### ✓ 按业务竖切

```
modules/
├── agents/           # Agent 配置管理
├── execution/        # 运行核心
├── conversations/    # 会话管理
└── admin/            # 管理后台
```

### ✗ 不要按技术横切

```
modules/
├── repositories/     # ✗ 不要这样
├── services/         # ✗ 不要这样
└── controllers/      # ✗ 不要这样
```

### ✓ 整洁架构分层

```
modules/users/
├── presentation/     # HTTP 层
│   ├── router.py
│   └── schemas.py
├── application/      # 业务逻辑
│   └── service.py
└── infrastructure/   # 数据访问
    ├── orm.py
    └── repo.py
```

### ✓ 跨模块通过 public.py

```python
# modules/agents/public.py
class PublicAgentCapability:
    async def get_agent(self, agent_id: str):
        service = AgentService()
        return await service.get_agent(agent_id)

# modules/shared.py
from boagent.modules.agents.public import PublicAgentCapability

# modules/execution/application/service.py
from boagent.modules.shared import PublicAgentCapability

async def run_agent(agent_id: str):
    agent_cap = PublicAgentCapability()
    agent = await agent_cap.get_agent(agent_id)
    # ...
```

## 命名规范

### ✓ 函数和变量用 snake_case

```python
def create_access_token(user_id: str) -> str:
    pass

user_count = 10
redis_client = RedisClient()
```

### ✓ 类用 PascalCase

```python
class DatabaseManager:
    pass

class UserRepository(BaseRepository):
    pass
```

### ✓ 异步方法以 'a' 开头

```python
class Repository:
    def get_by_id(self, id: str) -> Entity:
        """同步版本"""
        pass
    
    async def aget_by_id(self, id: str) -> Entity:
        """异步版本"""
        pass
```

## 类型注解

### ✓ 公共方法必须有类型注解

```python
def process_data(input: str, count: int = 10) -> dict[str, Any]:
    pass

async def fetch_user(user_id: str) -> User | None:
    pass
```

### ✓ 使用新式类型注解

```python
# ✓ Python 3.12+
def get_users() -> list[User]:
    pass

def find_user(id: str) -> User | None:
    pass

# ✗ 旧式
from typing import List, Optional

def get_users() -> List[User]:
    pass

def find_user(id: str) -> Optional[User]:
    pass
```

## 代码检查

### ✓ 完成后运行检查

```bash
# 检查导入
python3 scripts/check_imports.py

# 或使用命令
/pydev:check imports
```

## Git 提交规范

从 CLAUDE.md 提取：

- 格式：`type(scope): 摘要`
- scope 写模块名：`feat(core)`, `fix(agents)`
- type: `feat` / `fix` / `docs` / `refactor` / `test` / `chore`
- 不要包含 `Co-Authored-By:`

```bash
# ✓ 正确
git commit -m "feat(core): 实现 Redis 缓存层"
git commit -m "fix(agents): 修复 Agent 配置加载问题"

# ✗ 错误
git commit -m "update code"
git commit -m "fix bug"
```

## 测试要求

从 CLAUDE.md 提取：

- **所有功能开发必须编写测试用例**
- 测试与代码同一份提交
- 测试位置：`backend/tests/modules/<name>/`

```python
import pytest
from boagent.core.infra.database import UnitOfWork

@pytest.mark.asyncio
async def test_create_user():
    async with UnitOfWork() as uow:
        repo = UserRepository(uow.session)
        user = UserORM(name="test")
        await repo.asave(user)
        
        found = await repo.aget_by_id(user.id)
        assert found.name == "test"
```

## 更多资源

- 代码风格：`/pydev:style`
- 架构约束：`/pydev:arch`
- 数据库资源：`/pydev:resource database`
- 缓存资源：`/pydev:resource cache`
