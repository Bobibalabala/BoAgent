# core/infra/database

关系库连接和事务边界。只造引擎、Session、工作单元。**表、仓储、迁移不放这里。**

本目录。URL 只从 `settings.database_url` 取。运行连 MySQL，测试换 SQLite，见 [stack.md](../../../../../docs/stack.md)。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 引擎、Session 工厂 | 各模块 `orm.py` / `repo.py` |
| 请求级（或任务级）UoW | Alembic 版本（在 `backend/alembic/`） |
| 提交 / 回滚的唯一出口 | 业务「什么时候算成功」的语义 |

SQLAlchemy Declarative Base 仅提供共享 metadata 根，不包含业务表；业务 ORM 仍由各模块的 `infrastructure/orm.py` 定义。Alembic 环境显式导入迁移所需 ORM，使 metadata 可见；core 常驻代码不得 import modules。

仓库只读写，不 `commit` / `rollback` / `close`。一次请求一个 Session，中间件收尾。

## session.py

### 职责

管理数据库引擎与 Session 工厂。使用 `DatabaseManager` 类封装，进程启动时初始化一次，全局共享。

**核心对象：**

- **Engine**：数据库引擎，内含连接池，负责管理物理连接
- **SessionFactory**：Session 工厂，基于 Engine 创建，用于生成 Session 实例
- **Session**：会话对象，从连接池借用连接，执行 SQL 和对象追踪

### 设计要点

**类封装**：使用 `DatabaseManager` 类管理引擎和 Session 工厂，所有状态和方法封装在类内部，便于扩展和切换数据库。

**单例模式**：`DatabaseManager` 进程内单例，通过类方法 `get_instance()` 获取。避免多次创建引擎。

**环境适配**：根据 `database_url` 前缀自动识别 SQLite/MySQL/PostgreSQL 等，应用对应配置。不要写 `if settings.app_env == 'test'`。

**连接池配置**：
- SQLite：禁用连接池（单文件数据库，`poolclass=None`）
- MySQL/PostgreSQL：使用 QueuePool，配置 `pool_size`、`max_overflow`、`pool_recycle`、`pool_pre_ping`

**初始化时机**：`main.py` 的 `startup` 事件中调用 `DatabaseManager.get_instance().startup()` 初始化，`shutdown` 事件中调用 `shutdown()` 释放连接。

**扩展性**：如果将来需要多数据库（主从、分库），可以创建多个 `DatabaseManager` 实例。

### 类接口

```python
class DatabaseManager:
    """数据库管理器 - 管理引擎、连接池和 Session 工厂。
    
    单例模式，进程内唯一实例。
    同时支持同步和异步操作，异步方法以 'a' 开头。
    """
    
    _instance: 'DatabaseManager | None' = None
    
    def __init__(self, database_url: str | None = None):
        """初始化数据库管理器。
        
        Args:
            database_url: 数据库连接 URL，默认从 settings 读取
        """
    
    @classmethod
    def get_instance(cls) -> 'DatabaseManager':
        """获取全局单例。
        
        懒加载，首次调用时创建实例。
        
        Returns:
            DatabaseManager: 全局数据库管理器实例
        """
    
    def startup(self) -> None:
        """启动（同步）：创建引擎和连接池。
        
        根据 database_url 识别数据库类型并应用对应配置：
        - SQLite：禁用连接池，check_same_thread=False
        - MySQL/PostgreSQL：启用连接池
          - pool_size=5：常驻连接数
          - max_overflow=10：峰值时额外创建数
          - pool_timeout=30：等待连接超时（秒）
          - pool_recycle=3600：回收连接时间
          - pool_pre_ping=True：使用前检查连接有效性
        """
    
    async def astartup(self) -> None:
        """启动（异步）：创建异步引擎和连接池。
        
        URL 自动转换为异步驱动：
        - sqlite:/// → sqlite+aiosqlite:///
        - mysql:// → mysql+aiomysql://
        - postgresql:// → postgresql+asyncpg://
        
        由 main.py 的 lifespan 事件调用。推荐用于 FastAPI。
        """
    
    def shutdown(self) -> None:
        """关闭（同步）：释放所有连接。"""
    
    async def ashutdown(self) -> None:
        """关闭（异步）：释放所有连接。"""
    
    def get_engine(self) -> Engine:
        """获取引擎实例（同步）。
        
        Returns:
            Engine: 数据库引擎
        
        Raises:
            RuntimeError: 如果未调用 startup() 初始化
        """
    
    def aget_engine(self) -> AsyncEngine:
        """获取引擎实例（异步）。
        
        Returns:
            AsyncEngine: 异步数据库引擎
        
        Raises:
            RuntimeError: 如果未调用 astartup() 初始化
        """
    
    def create_session(self) -> Session:
        """创建新的 Session 实例（同步）。
        
        从连接池借用连接，供 UnitOfWork 使用。
        
        Returns:
            Session: 新的会话实例
        
        Raises:
            RuntimeError: 如果未调用 startup() 初始化
        """
    
    def acreate_session(self) -> AsyncSession:
        """创建新的异步 Session 实例（异步）。
        
        从连接池借用连接，供 UnitOfWork 使用。
        
        Returns:
            AsyncSession: 新的异步会话实例
        
        Raises:
            RuntimeError: 如果未调用 astartup() 初始化
        """
```

### 连接池行为

```
进程启动
  └─ DatabaseManager.get_instance().startup()
     └─ 创建 Engine（包含连接池）

请求 1 → Session 从池借 conn1
请求 2 → Session 从池借 conn2
...
请求 N → 池用完 → 创建临时连接（max_overflow）
请求完成 → Session.close() → 归还连接到池

进程关闭
  └─ DatabaseManager.get_instance().shutdown()
     └─ engine.dispose() 关闭所有连接
```

### 使用方式

```python
# 同步方式
db = DatabaseManager.get_instance()
session = db.create_session()

# 异步方式（推荐用于 FastAPI）
db = DatabaseManager.get_instance()
session = db.acreate_session()

# 获取引擎（少数场景，如 Alembic）
engine = db.get_engine()
async_engine = db.aget_engine()
```

连接池参数初期使用推荐值。真有性能瓶颈时可将参数提取到 Settings，在 `startup()` 时动态配置。

## unit_of_work.py

### 职责

管理 Session 的生命周期和事务边界。包住一个完整的业务操作：进入时创建 Session，退出时根据结果决定 commit 或 rollback，最终 close 归还连接。

同时支持同步和异步上下文管理器。

### 设计要点

**上下文管理器**：使用 `with UnitOfWork()` 或 `async with UnitOfWork()` 模式，自动处理事务和资源释放。

**职责分离**：
- UoW 负责事务管理（commit/rollback/close）
- Repository 负责数据访问（只用 session，不 commit）
- Service 负责业务逻辑（调用 repo，不关心事务）

**异常处理**：
- `__exit__` / `__aexit__` 中根据 `exc_type` 判断：
  - `None`：无异常，commit
  - 非 `None`：有异常，rollback
- `finally` 确保 `close` 一定执行，归还连接

### 使用场景

**HTTP 请求**：由 `core/middleware/session.py` 自动创建 UoW，挂到 `request.state`，出口自动提交或回滚。

**非 HTTP 入口**（如以后的队列任务）：没有中间件，手动 `with UnitOfWork()` 或 `async with UnitOfWork()`。

**模块装配**：`presentation/deps.py` 装配仓储时传入 `uow.session`，不要让 repo 自己 import 引擎或创建 Session。

### 接口

```python
class UnitOfWork:
    session: Session | AsyncSession | None
    
    def __enter__(self) -> Self:
        """创建 Session（同步），从连接池借用连接。"""
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """根据异常决定 commit/rollback（同步），最终 close。"""
    
    async def __aenter__(self) -> Self:
        """创建 AsyncSession（异步），从连接池借用连接。"""
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """根据异常决定 commit/rollback（异步），最终 close。"""
    
    def commit(self) -> None:
        """手动提交（同步）。"""
    
    async def acommit(self) -> None:
        """手动提交（异步）。"""
    
    def rollback(self) -> None:
        """手动回滚（同步）。"""
    
    async def arollback(self) -> None:
        """手动回滚（异步）。"""
```

### 使用示例

```python
# 同步方式（如队列任务）
with UnitOfWork() as uow:
    repo = UserRepo(uow.session)
    user = repo.get_by_id("u1")
    user.name = "Alice"
    repo.save(user)
# 自动 commit

# 异步方式（推荐用于 FastAPI）
async with UnitOfWork() as uow:
    repo = UserRepo(uow.session)
    user = await repo.get_by_id("u1")
    user.name = "Alice"
    await repo.save(user)
# 自动 commit

# 异常自动回滚
async with UnitOfWork() as uow:
    repo = UserRepo(uow.session)
    user = User(email="invalid")  # 假设这里验证失败
    await repo.save(user)
    raise ValueError("验证失败")
# 自动 rollback
```

## 和请求怎么接

```
中间件 session     打开 UoW / Session
endpoint / service 调本模块 repo
repo               只用 uow.session，不 commit
中间件出口         响应 < 400 commit，否则 rollback
```

中间件按**响应状态码**收尾，不是按异常。业务失败抛的是 `AppError`，在到达 Session 中间件前已被 `http/handlers` 转成 4xx/5xx 响应，异常分支看不到；所以判据取 `http.response.start` 的状态码。真出现 handler 也没接住的异常时，兜底回滚后再交给 `http/handlers` 包信封。不要在 handler 里补 `commit`。实现见 [middleware.md](../../middleware/middleware.md)。

一个请求里多个模块写库，共用这一份 UoW，要一起成功或一起失败。不要为「这个模块单独提交」再开 Session。

## 数据库字段设计规则

### 固定枚举使用数字编码

字段取值集合固定、由代码定义的枚举，数据库只保存稳定的数字编码，不保存枚举名称字符串，以减少无意义的存储开销。领域层和 ORM 映射层负责在数字编码与枚举对象之间转换；接口层按 API 契约输出可读的枚举值。

- 使用适合范围的整数类型（通常为 `SMALLINT`），并在代码中使用 `IntEnum` 或等价的稳定映射。
- 编码一旦发布即不可复用或重排；废弃值保留，避免历史数据被重新解释。
- 不要将业务数据强行数字化：名称、描述、对象 Key、MIME 类型等仍保存原始字符串。
- 布尔字段使用数据库布尔类型；只有固定多值集合才适用本规则。
- 数据库原生 `ENUM` 不作为默认方案，新增或调整取值应由代码映射和迁移控制。

示例：

```python
class SkillStatus(IntEnum):
    DRAFT = 0
    READY = 1
    DELETING = 2
    INVALID = 3
```

数据库保存 `0`、`1`、`2` 或 `3`，不保存 `draft`、`ready` 等名称。即使 `DRAFT` 后续废弃，也不能把 `0` 分配给新的状态。

## repository.py

### 职责

提供仓储基类 `BaseRepository`，规范数据库操作方式。各模块仓储继承此类，获得标准 CRUD 方法和操作约束。

### 设计要点

**单一聚合根原则**：每个仓储只操作一张表（一个聚合根），不跨表查询，不调用其它仓储。

**泛型设计**：`BaseRepository[T]` 支持任意 ORM 模型，类型安全。

**标准操作**：提供 `get_by_id`、`save`、`delete`、`list_by_ids` 等常用方法，减少重复代码。

**不调用 commit**：所有方法只操作 session，不提交事务，由 UoW 管理。

**可扩展**：子类添加自定义查询方法（如 `get_by_email`），使用 `select()` 构造查询。

### 类接口

```python
class BaseRepository(Generic[T]):
    """仓储基类。
    
    职责：
    - 封装单表的 CRUD 操作
    - 规范查询方式（只用 select()）
    - 不跨表、不调用其它仓储、不 commit
    """
    
    def __init__(self, session: Session, model: Type[T]):
        """初始化仓储。
        
        Args:
            session: 数据库会话（从 UoW 注入）
            model: ORM 模型类
        """
    
    # 单对象操作
    def get_by_id(self, id: str) -> T | None: ...
    def save(self, entity: T) -> T: ...
    def delete(self, entity: T) -> None: ...
    def delete_by_id(self, id: str) -> bool: ...
    def exists(self, id: str) -> bool: ...
    
    # 集合操作
    def list_by_ids(self, ids: Sequence[str]) -> list[T]: ...
    def list_all(self, limit: int | None = None) -> list[T]: ...
    def count(self) -> int: ...
```

### 模块仓储示例

```python
# modules/users/infrastructure/repo.py

from boagent.core.db.repository import BaseRepository
from sqlalchemy import select

class UserRepository(BaseRepository[UserORM]):
    """用户仓储。"""
    
    def __init__(self, session: Session):
        super().__init__(session, UserORM)
    
    def get_by_email(self, email: str) -> UserORM | None:
        """自定义查询：根据邮箱获取用户。"""
        stmt = select(UserORM).where(UserORM.email == email)
        return self.session.scalar(stmt)
    
    def list_by_status(self, status: str) -> list[UserORM]:
        """自定义查询：根据状态获取用户列表。"""
        stmt = select(UserORM).where(UserORM.status == status)
        return list(self.session.scalars(stmt).all())
```

## 数据库操作规范

### 允许的操作

**单对象操作**（通过 BaseRepository）：
- `get_by_id(id)` - 按 ID 获取
- `save(entity)` - 保存（新增或更新）
- `delete(entity)` - 删除对象
- `exists(id)` - 检查存在

**集合操作**（通过 BaseRepository）：
- `list_by_ids(ids)` - 批量获取
- `list_all(limit)` - 获取全部
- `count()` - 统计数量

**自定义查询**（仓储内实现）：
- `get_by_xxx(value)` - 单个对象查询
- `list_by_xxx(value)` - 列表查询
- 使用 `select()` 构造查询，不用原生 SQL

### 禁止的操作

❌ **原生 SQL 字符串**：`session.execute(text("SELECT * FROM users"))` - 绕过 ORM，难以维护

❌ **跨表 JOIN（写操作）**：仓储内不 JOIN 其它表 - 破坏单一职责

❌ **调用其它仓储**：`user_repo` 内调用 `agent_repo` - 破坏分层

❌ **包含业务逻辑**：SQL 中的 `CASE WHEN`、复杂计算 - 应该在领域层

❌ **调用 commit/rollback**：破坏事务边界，由 UoW 管理

### 只读查询例外

只读查询（列表页、统计）可以跨表 JOIN 优化，不需要通过仓储：

```python
# modules/agents/application/queries.py

class AgentQueryService:
    """只读查询服务 - 可以跨表优化。"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def list_agents_with_configs(self, user_id: str):
        """列表查询：Agent + Config（JOIN）。"""
        stmt = (
            select(AgentORM, AgentConfigORM)
            .join(AgentConfigORM)
            .where(AgentORM.user_id == user_id)
        )
        return self.session.execute(stmt).all()
```

**CQRS 分离**：
- **写操作（命令）**：必须通过仓储，遵守单表原则
- **读操作（查询）**：可以直接 JOIN，优化性能

## 多表操作规范

### 原则

1. **仓储只操作单表** - 一个仓储对应一个聚合根（通常是一张表）
2. **Service 层组合多个仓储** - 业务逻辑在 Application Service
3. **事务由 UoW 管理** - 多个仓储操作在同一 UoW 内，保证原子性
4. **只读查询可以跨表** - 性能优化不受单表限制

### 主策略：Service 组合多个 Repo

**适用场景**：创建、更新、删除关联数据（80% 场景）

```python
# modules/agents/application/service.py

class AgentService:
    """Agent 应用服务。"""
    
    def __init__(
        self,
        agent_repo: AgentRepository,
        config_repo: AgentConfigRepository
    ):
        self.agent_repo = agent_repo
        self.config_repo = config_repo
    
    def create_agent_with_config(
        self,
        agent_data: CreateAgentDTO,
        config_data: AgentConfigDTO
    ) -> AgentDetailDTO:
        """创建 Agent 和配置（多表操作）。
        
        两个仓储操作在同一事务内，要么全成功要么全失败。
        """
        # 1. 创建 Agent
        agent = Agent(
            id=new_id("agent_"),
            name=agent_data.name
        )
        agent = self.agent_repo.save(agent)
        # flush 后 agent.id 已有值
        
        # 2. 创建配置（依赖 agent.id）
        config = AgentConfig(
            id=new_id("cfg_"),
            agent_id=agent.id,
            model=config_data.model
        )
        config = self.config_repo.save(config)
        
        # 3. 不调用 commit，由 UoW 管理
        return AgentDetailDTO.from_entities(agent, config)
    
    def delete_agent(self, agent_id: str) -> None:
        """删除 Agent 及配置（级联删除）。"""
        # 1. 先删配置
        configs = self.config_repo.list_by_agent_id(agent_id)
        for config in configs:
            self.config_repo.delete(config)
        
        # 2. 再删 Agent
        agent = self.agent_repo.get_by_id(agent_id)
        if agent:
            self.agent_repo.delete(agent)
```

**使用（在 Endpoint）：**

```python
# modules/agents/presentation/router.py

@router.post("/agents")
def create_agent(
    data: CreateAgentRequest,
    uow: UnitOfWork = Depends(get_uow)
):
    """创建 Agent。"""
    with uow:  # 事务开始
        # 装配仓储
        agent_repo = AgentRepository(uow.session)
        config_repo = AgentConfigRepository(uow.session)
        
        # 调用 Service
        service = AgentService(agent_repo, config_repo)
        result = service.create_agent_with_config(
            agent_data=data.agent,
            config_data=data.config
        )
        # 退出 with 块时自动 commit
    
    return success_response(result)
```

**优点：**
- ✅ 职责清晰：Service 编排业务，Repo 只管存储
- ✅ 事务一致性：共用一个 UoW，原子操作
- ✅ 易测试：可以 mock 仓储
- ✅ 易扩展：加新仓储即可

### 辅助策略：只读查询跨表

**适用场景**：列表页、报表、统计（15% 场景）

```python
# modules/agents/application/queries.py

class AgentQueryService:
    """查询服务 - 只读操作可以跨表优化。"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def list_user_agents_with_configs(self, user_id: str):
        """查询用户的 Agent 列表（含配置）。"""
        stmt = (
            select(
                AgentORM.id,
                AgentORM.name,
                AgentConfigORM.model,
                AgentConfigORM.temperature
            )
            .join(AgentConfigORM)
            .where(AgentORM.user_id == user_id)
            .order_by(AgentORM.created_at.desc())
        )
        results = self.session.execute(stmt).all()
        return [AgentListItemDTO.from_row(row) for row in results]
```

**关键区分：**
- **写操作（命令）** → 通过 Service + Repo，遵守单表原则
- **读操作（查询）** → 直接优化查询，可以 JOIN

### 高级策略：聚合根模式（按需使用）

**适用场景**（5% 场景）：
- 强生命周期绑定（如订单和订单项）
- 复杂不变量（如配置间有约束）
- 频繁一起加载

**暂时不推荐使用**。初期项目用 Service 组合即可，发现某个关系确实复杂时再重构为聚合根。

### 处理策略总结

| 场景 | 策略 | 示例 |
|------|------|------|
| 创建关联数据 | Service 组合多个 Repo | Agent + Config |
| 更新多表 | Service 组合多个 Repo | 修改 Agent 和 Config |
| 删除级联 | Service 先删子表再删主表 | 删 Config 再删 Agent |
| 列表查询 | QueryService 直接 JOIN | Agent 列表含 Config |
| 统计报表 | QueryService 直接聚合 | 统计各模型 Agent 数量 |

### 事务一致性保证

所有写操作在同一个 UoW 内，保证原子性：

```python
with UnitOfWork() as uow:
    repo_a = RepoA(uow.session)
    repo_b = RepoB(uow.session)
    
    repo_a.save(entity_a)
    repo_b.save(entity_b)
    
    # 要么全成功（commit）
    # 要么全失败（rollback）
```

多个模块的写操作也共用一个 UoW，确保跨模块的一致性。

## 不放进去的

- 业务表映射：各模块 `orm.py`。
- 查询：各模块 `repo.py`。
- 迁移脚本：`alembic/`。
- Redis / MinIO：`core/clients/`。

测试覆盖 `database_url`（SQLite），不要在 `session.py` 写测试专用路径。
