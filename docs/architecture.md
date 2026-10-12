# 架构

模块化单体：一个 FastAPI 进程。按业务分模块，不按 controller / service / repo 横切。任务队列以后再规划，不预建 `celery_app.py`。业务含义见 [business.md](business.md)，技术见 [stack.md](stack.md)。改本文走 `/opsx:propose`。

## 两个核

- **配置核 `agents`**：货架（模型、工具、MCP、技能、记忆方案）只被 Agent 绑定。发布时校验、写快照、铺工作区。
- **运行核 `execution`**：一轮聊天当场拼配置、模型、工具、会话、工作区、记忆，旁路写日志。只有这里允许变重。

`sessions` 是会话资产，不是执行引擎。`admin` 是管理面，不是和核同级的业务。

## Agent 运行时内核与执行装配

配置核保存的是业务配置，运行核使用的是一次发布产生的配置快照。二者之间由 `core/aicore` 提供稳定的 Agent 运行时构造能力：它不读取业务模块，也不持有业务 ORM；`execution` 根据已发布快照决定本次运行需要哪些能力，并调用 `aicore` 将配置转换为运行时实例。

### 三个边界

| 边界 | 职责 | 不负责 |
|------|------|--------|
| `modules/*` | 管理模型、工具、MCP、技能、记忆方案和 Agent 定义；处理权限、版本、发布与快照 | 创建 LangChain/LangGraph/DeepAgents 实例，驱动一轮执行 |
| `core/aicore` | 提供模型、工具、MCP、Skill、Memory、History、Agent 等运行时能力的配置协议、注册表、Builder 和实现 | 查询业务模块、读取业务 ORM、判断用户权限、管理会话或持久化执行结果 |
| `modules/execution` | 读取已发布配置，按需请求运行时能力，装配 Agent 和 `ExecutionContext`，驱动一轮并处理事件、取消、恢复和结果保存 | 在业务流程中散落具体供应商或 Agent 框架判断 |

`core/aicore` 是独立的 Runtime Construction Kernel。它可以依赖 LangChain、LangGraph、DeepAgents、MCP SDK 和模型供应商 SDK 等技术实现，但禁止依赖 `modules/*`、`modules/execution`、业务 ORM 或业务 Service。`core` 不 import `modules` 的约束继续有效。

### 配置到实例化到装配

```text
配置期
  models / tools / mcp / skills / memory
        │  Agent 只保存引用
        ▼
  Agent 发布校验 → 生成不可变的 AgentVersionSnapshot
        │
        │  execution 读取已发布快照
        ▼
执行期：ExecutionService
  解析 runtime_type、model_config、tool_configs、mcp_configs、skill_configs
        │
        ├── aicore.model_registry.create(model_config)
        ├── aicore.tool_registry.create(tool_config)
        ├── aicore.mcp_registry.create(mcp_config)
        ├── aicore.skill_registry.create(skill_config)
        ├── aicore.history_registry.create(history_config)
        └── aicore.memory_registry.create(memory_config)
        │
        ▼
  aicore.agent_registry.get(runtime_type)
        │  取得 LangGraph ReAct Agent、DeepAgent 等 Agent Builder
        ▼
  AgentBuilder.build(
      model=..., tools=..., mcp=..., skills=..., options=...
  )
        │
        ▼
  AgentRuntime 实例
        │
        ├── execution 按需加载 HistoryRuntime / MemoryRuntime
        ├── execution 组装 ExecutionContext
        └── execution 驱动 invoke / stream / pause / resume / cancel
```

`Config → Registry/Builder → Runtime` 是 `aicore` 各类能力的统一模式。`execution` 可以决定本轮是否需要历史、记忆或工作区，但不实现“如何根据供应商、工具类型或 Agent 类型创建对象”。例如 `runtime_type` 到 LangGraph ReAct Agent 或 DeepAgent 的映射由 `aicore` 注册表维护，不在 execution 中使用 `if/elif` 分支。

Agent 的构造依赖和本次执行上下文必须分开：模型、工具、MCP、技能等是 Agent 的装配依赖；历史消息、检索到的记忆、用户输入、会话、工作区和运行限制属于本次 `ExecutionContext`。执行上下文由 `execution` 按业务需要装配，并传给已经创建的 AgentRuntime。

### 运行时依赖方向

```text
modules/models, tools, mcp, skills, memory, agents
                         │ 提供已解析的配置/发布快照
                         ▼
                 modules/execution
                         │ 调用稳定的 aicore API
                         ▼
                    core/aicore
                         │ 技术适配
                         ▼
       LangChain / LangGraph / DeepAgents / MCP SDK
```

运行时事件也由平台定义，再由 `aicore` 适配框架事件；LangGraph 等框架的原始事件不直接成为 WebSocket 或持久化协议。至少需要覆盖 Agent 开始、文本增量、工具调用、审批等待、暂停/恢复、完成、失败和取消等生命周期。

### MCP 配置、发布与运行边界

MCP 连接配置、Agent MCP 绑定、发布快照和运行时连接分属不同边界，不能互相替代：

```text
modules/mcp（可重建连接配置、权限、凭据引用、实时 discovery）
                         │
                         ▼
modules/agents（mcp_id + allowed_tools → 发布时冻结连接/namespace/白名单）
                         │ 不可变 published snapshot
                         ▼
modules/execution（执行期解析凭据、重新 discovery、装配并回收 Runtime）
                         │ 稳定 AICore API
                         ▼
core/aicore/mcp（FastMCP Client/Transport + langchain.mcp.MCPAdapter）
```

- MCP 目录不持久化工具目录、Schema、`FastMCP Client`、`MCPAdapter` 或 LangChain 工具实例。实时 discovery 是编辑、发布和执行的边界校验；可保存的最近探测摘要仅供展示，不作为授权依据。
- Agent 编辑态保存 `{mcp_id, allowed_tools}`。`allowed_tools=["*"]` 表示当前 MCP 的全部工具，空列表表示无工具，具体值必须是 MCP Server 原始名称，不能混入通配符。运行时再以 `tool_namespace_original_name` 生成最终工具名。
- 发布必须重新 discovery，拒绝已禁用/删除的 MCP、缺失的具体工具和最终名称冲突；快照只保存可安全重建的连接配置、namespace 和白名单语义，凭据仅保存加密值或引用。目录后续变化不得改写已发布版本。
- 执行期 `MCPRuntime` 的生命周期覆盖 discovery、Agent 构造和工具调用，结束时必须 `aclose()`。连接、超时、筛选、转换和下游异常由 execution 转成平台稳定错误/事件，不能泄露凭据或堆栈。
- `modules/mcp` 负责业务 CRUD、权限、SSRF/STDIO 策略和探测入口；`modules/agents` 负责绑定、发布校验与快照；`modules/execution` 负责本轮装配和资源回收；`core/aicore/mcp` 只负责技术适配，不读取业务模块、ORM 或权限。

### 依赖与 beta API 回归记录

当前锁定依赖（`backend/uv.lock`）为 `langchain==1.4.3`、`langchain-core==1.6.6`、`fastmcp==4.0.10`、其传递依赖 `mcp==2.2.0`，另有 `deepagents==0.7.21`。项目显式使用 LangChain 的 beta 入口 `langchain.mcp.MCPAdapter`，以及 FastMCP 4.0.10 的 `Client`、`SSETransport`、`StreamableHttpTransport` 和 `StdioTransport`；当前环境导入时会产生 `LangChainBetaWarning`，这不是可忽略的兼容性承诺。

升级上述任一包时，必须在同一变更中重新确认：`MCPAdapter(target)` 的构造及 `async with`/`list_tools()` 生命周期、FastMCP 三种 transport 的参数和 timeout 行为、工具返回对象能否继续映射为 `BaseTool`、工具重命名后的 Schema/调用行为，以及异常和 `aclose()` 资源释放。不得未经回归直接升级或引入独立 `langchain-mcp-adapters` 替代当前 beta API。至少覆盖远程 SSE、Streamable HTTP、STDIO（按策略）、wildcard/空/具体白名单、namespace 冲突、超时、连接失败和关闭失败；真实 Server 场景标记为集成测试。


```
BoAgent/
├── backend/
│   ├── alembic/
│   │   ├── alembic.md
│   │   └── versions/
│   ├── pyproject.toml
│   ├── boagent/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config/
│   │   │   │   ├── config.md
│   │   │   │   └── settings.py
│   │   │   ├── common/
│   │   │   │   ├── common.md
│   │   │   │   ├── clock.py
│   │   │   │   └── ids.py
│   │   │   ├── http/
│   │   │   │   ├── http.md
│   │   │   │   ├── deps.py
│   │   │   │   ├── exceptions.py
│   │   │   │   ├── handlers.py
│   │   │   │   └── responses.py
│   │   │   ├── security/
│   │   │   │   ├── security.md
│   │   │   │   ├── crypto.py
│   │   │   │   ├── jwt.py
│   │   │   │   └── password.py
│   │   │   ├── aicore/
│   │   │   │   ├── aicore.md
│   │   │   │   └── __init__.py
│   │   │   ├── infra/
│   │   │   │   ├── infra.md
│   │   │   │   ├── database/
│   │   │   │   │   ├── database.md
│   │   │   │   │   ├── session.py
│   │   │   │   │   ├── unit_of_work.py
│   │   │   │   │   └── repository.py
│   │   │   │   ├── cache/
│   │   │   │   │   ├── base.py
│   │   │   │   │   ├── redis.py
│   │   │   │   │   └── memory.py
│   │   │   │   ├── storage/
│   │   │   │   │   ├── client.py
│   │   │   │   │   └── README.md
│   │   │   │   ├── vector/
│   │   │   │   │   ├── vector.md
│   │   │   │   │   ├── base.py
│   │   │   │   │   ├── milvus.py
│   │   │   │   │   └── memory.py
│   │   │   │   ├── graph/
│   │   │   │   │   ├── graph.md
│   │   │   │   │   ├── base.py
│   │   │   │   │   └── nebula.py
│   │   │   │   └── search/
│   │   │   │       ├── search.md
│   │   │   │       ├── base.py
│   │   │   │       └── elasticsearch.py
│   │   │   ├── middleware/
│   │   │   │   ├── middleware.md
│   │   │   │   ├── cors.py
│   │   │   │   ├── request_id.py
│   │   │   │   └── session.py
│   │   │   └── logging/
│   │   │       ├── logging.md
│   │   │       └── setup.py
│   │   └── modules/
│   │       ├── modules.md
│   │       ├── shared.py
│   │       └── <name>/
│   │           ├── public.py
│   │           ├── presentation/
│   │           │   ├── router.py
│   │           │   ├── deps.py
│   │           │   ├── middleware.py
│   │           │   └── schemas.py
│   │           ├── application/
│   │           │   └── service.py
│   │           ├── domain/
│   │           └── infrastructure/
│   │               ├── repo.py
│   │               └── orm.py
│   └── tests/
│       └── modules/
│           └── <name>/
├── frontend/
│   ├── apps/
│   │   └── web/
│   │       └── src/
│   │           ├── app/
│   │           ├── pages/
│   │           ├── features/
│   │           │   └── <name>/
│   │           │       ├── components/
│   │           │       ├── hooks/
│   │           │       ├── services/
│   │           │       └── stores/
│   │           └── shared/
│   ├── packages/
│   │   ├── ui/
│   │   └── api-client/
│   ├── package.json
│   └── pnpm-workspace.yaml
├── docs/
│   ├── architecture.md
│   ├── business.md
│   ├── stack.md
│   └── modules/
│       ├── _template/
│       │   ├── api.md
│       │   └── tables.md
│       └── <name>/
│           ├── api.md
│           └── tables.md
├── openspec/
└── .cursor/
    └── rules/
        ├── backend.mdc
        ├── frontend.mdc
        └── boagent.mdc
```

模块怎么切、怎么写见 [modules.md](../backend/boagent/modules/modules.md)。每个模块按整洁架构分表现 / 应用 / 领域 / 基础设施；空层不建。跨模块只经 `shared.py` 用对方的 `Public<名>Capability`。本模块在 `presentation/deps.py` 装配；模块中间层写在 `presentation/middleware.py`。

前端全部在 `frontend/`，与 `backend/` 并列；不要把 `apps/`、`packages/` 放到仓库根。`frontend/` 是 pnpm workspace：`apps/*` 是可部署的前端面，`packages/*` 只给这些应用用，后端不引用。现在只建 `apps/web`。管理面先放 `features/admin`，不要预建空的 `apps/admin`、`apps/embed`。`pages/` 只挂路由；业务在 `features/`，与后端 `modules/<name>/`、`docs/modules/<name>/` 对齐。跨应用 UI 和 API 客户端放 `packages/ui`、`packages/api-client`。应用可依赖 `packages/*`，`packages/*` 不许依赖 `apps/*`。

## core

进程底座，按横切能力分目录，不是业务。没有的能力不预建空目录。设计文档与代码同目录，不另放 `docs/architecture/`。

### config/

环境变量和进程配置。实现计划见 [config.md](../backend/boagent/core/config/config.md)。

| 文件 | 作用 |
|------|------|
| `settings.py` | 读取环境、暴露 Settings；各处只从这里取配置 |

### common/

全站通用工具：一类一个文件。实现见 [common.md](../backend/boagent/core/common/common.md)。

| 文件 | 作用 |
|------|------|
| `ids.py` | `new_id`：UUID4 熵，可选前缀 / 中横杠 / 总长度 |
| `clock.py` | UTC：`current_date` / `current_time` / `now_iso` / `now_ms` / `now_ns` |

### http/

HTTP 协议层：全站 Depends、统一信封、异常类型与转换。`main.py` 注册处理器。实现计划见 [http.md](../backend/boagent/core/http/http.md)。

| 文件 | 作用 |
|------|------|
| `deps.py` | 全站 Depends，主要是解析 JWT、得到 `user_id` |
| `exceptions.py` | 领域/协议错误类型（如未找到、冲突） |
| `handlers.py` | 把异常转成统一 JSON；含校验失败和兜底 500 |
| `responses.py` | 成功/分页响应包装 `{ code, message, request_id, data, timestamp }` |

### security/

密码、令牌、字段加密。不管路由能不能进（那是 `http/deps.py`）。实现计划见 [security.md](../backend/boagent/core/security/security.md)。

| 文件 | 作用 |
|------|------|
| `crypto.py` | 密钥等敏感字段加解密 |
| `jwt.py` | 签发、校验 JWT |
| `password.py` | 密码哈希与核对 |

### aicore/

Agent 运行时构造内核。设计见 [aicore.md](../backend/boagent/core/aicore/aicore.md)。该目录不属于业务模块，不读取业务配置表；它提供 Config、Registry/Builder、Runtime 等稳定协议和 LangChain/LangGraph/DeepAgents 等技术适配。`modules/execution` 负责用发布快照驱动这些能力的实例化与 Agent 装配。

### infra/

基础设施层：统一管理所有外部数据存储和服务的连接。实现计划见 [infra.md](../backend/boagent/core/infra/infra.md)。

关系库连接和事务边界。各模块 ORM / repo 不放这里。详见 [database.md](../backend/boagent/core/infra/database/database.md)。

| 文件 | 作用 |
|------|------|
| `session.py` | 引擎、Session 工厂 |
| `unit_of_work.py` | 请求级工作单元；仓储不自己 `commit` |
| `repository.py` | 仓储基类 |

#### cache/

Redis 缓存层。详见 [`cache.md`](../backend/boagent/core/infra/cache/cache.md)。

| 文件 | 作用 |
|------|------|
| `redis.py` | RedisClient 单例，封装 redis-py |
| `cache.md` | 使用文档 |

#### storage/

对象存储（S3/MinIO）。详见 infra.md 和 storage/GUIDE.md。

| 文件 | 作用 |
|------|------|
| `s3.py` | S3Client 实现（boto3 + aioboto3） |
| `GUIDE.md` | 使用文档和 API 说明 |

#### vector/

向量数据库（Milvus/内存）。详见 [vector.md](../backend/boagent/core/infra/vector/vector.md)。

| 文件 | 作用 |
|------|------|
| `base.py` | 抽象基类 |
| `milvus.py` | Milvus 实现（TODO） |
| `memory.py` | 内存实现（TODO） |

#### graph/

图数据库（NebulaGraph）。详见 [graph.md](../backend/boagent/core/infra/graph/graph.md)。

| 文件 | 作用 |
|------|------|
| `base.py` | 抽象基类 |
| `nebula.py` | NebulaGraph 实现（TODO） |

#### search/

全文搜索（Elasticsearch）。详见 [search.md](../backend/boagent/core/infra/search/search.md)。

| 文件 | 作用 |
|------|------|
| `base.py` | 抽象基类 |
| `elasticsearch.py` | Elasticsearch 实现（TODO） |

### middleware/

Starlette 全站中间件：必须包住整段请求、且不认路由。模块审计/限流不要写在这里。实现计划见 [middleware.md](../backend/boagent/core/middleware/middleware.md)。

| 文件 | 作用 |
|------|------|
| `cors.py` | 跨域 |
| `request_id.py` | 生成/透传 request_id，写入日志与响应 |
| `session.py` | 请求开始打开 Session/UoW，结束时提交或回滚 |

### logging/

结构化日志。实现计划见 [logging.md](../backend/boagent/core/logging/logging.md)。

| 文件 | 作用 |
|------|------|
| `setup.py` | 初始化日志格式；带上 request_id |

## 请求拦截

没有单独的外层表现层。全站和模块用两套不同的机制，不要用 Starlette 中间件做「某个模块多记一条日志」。

```
Starlette 中间件（全站，认不出路由）
  request_id / CORS / Session·UoW
        │
        ▼
App 级 Depends（默认挂在 /api/v1）
  鉴权：解析 JWT，得到 user_id
        │
        ▼
模块 Router 的 dependencies
  该模块额外记录、限流、只要管理员
        │
        ▼
单条路由自己的 Depends（例外）
        │
        ▼
endpoint → service
```

- **中间件**只放必须包住整段请求、且不关心是哪条路由的事。仓库仍不自己 `commit`。
- **鉴权用 Depends，不用中间件**，便于登录/注册挂到没有鉴权的 router 上。
- **模块自定义中间层 = `APIRouter(dependencies=[...])`**，函数写在该模块 `presentation/middleware.py`。不要为每个模块再 `add_middleware`。
- `main.py` 只做：加全站中间件、`include_router`（带或不带鉴权）、注册异常处理。

## 路由与入口

HTTP `/api/v1`。资源 REST；命令 `POST /{id}/{action}`；聊天 WebSocket。细则见后端代码规范。
