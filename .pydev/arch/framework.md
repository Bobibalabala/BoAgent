# 架构约束：模块化单体 + 整洁架构

> 自动生成于 2026-09-21，从项目规则文档提取

## 项目架构规则

从 modules.md、architecture.md 和 CLAUDE.md 提取：

### 模块化单体架构

**单个 FastAPI 进程，按业务竖切模块**

- `core/` - 进程底座（基础设施）
- `modules/<name>/` - 业务模块

```
backend/boagent/
├── core/                    # 进程底座
│   ├── config/             # 配置管理
│   ├── http/               # HTTP 基础
│   ├── security/           # 安全
│   └── infra/              # 基础设施
│       ├── database/       # 数据库层
│       ├── cache/          # 缓存层
│       └── ...
└── modules/                # 业务模块
    ├── shared.py           # 跨模块入口
    └── <name>/             # 具体模块
```

### 整洁架构分层

**每个模块按整洁架构分层，依赖只朝里**：

```
表现层 presentation          入站适配器：HTTP / WebSocket
        ↓
应用层 application           用例：编排业务流程
        ↓
领域层 domain                规则与实体：不认框架
        ↓
基础设施层 infrastructure    出站适配器：数据库、IO
```

**目录结构**：

```
modules/<name>/
├── public.py             # 跨模块端口（可选）
├── presentation/
│   ├── router.py
│   ├── deps.py
│   └── schemas.py
├── application/
│   └── service.py
├── domain/               # 有独立规则才建
└── infrastructure/       # 有表才建
    ├── repo.py
    └── orm.py
```

**何时建**：
- 每个有 HTTP 的模块：`presentation/`、`application/`
- 有本模块表：`infrastructure/`
- 有不依赖 HTTP/ORM 的规则：`domain/`
- 外模块会用：`public.py`

**各层职责**：

| 层 | 作用 | 不管什么 |
|----|------|----------|
| 表现层 | 把协议（HTTP）转成对 application 的调用，路由、校验入参 | 业务规则、SQL、跨模块编排 |
| 应用层 | 一个用例一条方法，决定调用顺序、跨模块交互 | 路由、Header、ORM 细节 |
| 领域层 | 本模块真正的规则和实体，换掉框架仍成立 | HTTP、Session、外模块 |
| 基础设施层 | 持久化到本模块表，repo 查询不 commit | 用例顺序、HTTP、改别人的表 |

### 跨模块依赖规则

**模块间不直接导入，通过 public.py 暴露端口**

```
本模块 HTTP:
  presentation → application → 本模块 domain / infrastructure / core
                             ↘ 本模块 PublicXxxCapability（可选）

跨模块:
  外模块 application → shared.PublicXxxCapability → 本模块 domain / infrastructure
```

**示例**：

```python
# modules/agents/public.py
class PublicAgentCapability:
    """Agent 模块对外端口。"""
    
    async def get_agent(self, agent_id: str):
        # 调用本模块内部实现
        service = AgentService()
        return await service.get_agent(agent_id)

# modules/shared.py
from boagent.modules.agents.public import PublicAgentCapability

__all__ = [
    "PublicAgentCapability",
]

# modules/execution/application/service.py
from boagent.modules.shared import PublicAgentCapability

class ExecutionService:
    async def run_agent(self, agent_id: str):
        # 通过 public.py 跨模块调用
        agent_cap = PublicAgentCapability()
        agent = await agent_cap.get_agent(agent_id)
        # ...
```

**规则**：
- `public.py` 不是第五层，是给其它模块的入站端口
- 只碰本模块领域和基础设施，不碰表现层和应用层
- 外模块的应用层经 `shared` 调它

### 数据库操作规则

从 backend.mdc 和 database.md 提取：

**核心类**：
- `DatabaseManager` - 引擎和连接池管理
- `UnitOfWork` - 事务边界管理
- `BaseRepository` - 仓储基类

**关键规则**：

1. **推荐使用异步方法**
   - `astartup()`、`async with UnitOfWork()`、`aget_by_id()`、`asave()`
   - 避免阻塞 FastAPI 事件循环

2. **仓储只操作单表**
   - 继承 `BaseRepository`
   - 只负责单表 CRUD
   - 不调用 `commit()`

3. **Service 层组合仓储**
   - 多表操作在 Service 层
   - 使用 `async with UnitOfWork()` 管理事务

4. **只读查询可以跨表**
   - 可以直接 JOIN

```python
# ✓ 正确：仓储只操作单表
class UserRepository(BaseRepository[UserORM]):
    async def find_by_email(self, email: str) -> UserORM | None:
        stmt = select(UserORM).where(UserORM.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

# ✓ 正确：Service 层组合仓储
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

### 核心层使用规范

**直接使用 core 提供的类，不要重新封装**

```python
# ✓ 正确：直接使用 core
from boagent.core.infra.database import DatabaseManager, UnitOfWork
from boagent.core.infra.cache import RedisClient

async def my_service():
    async with UnitOfWork() as uow:
        repo = MyRepository(uow.session)
        await repo.asave(entity)

# ✗ 错误：模块层不要再封装
class MyDatabaseManager(DatabaseManager):  # 不要这样做
    pass
```

## 详细文档

- 完整架构：`docs/architecture.md`
- 模块化单体：`backend/boagent/modules/modules.md`
- 数据库设计：`backend/boagent/core/infra/database/database.md`
