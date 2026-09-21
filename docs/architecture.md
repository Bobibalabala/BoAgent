# 架构

模块化单体：一个 FastAPI 进程。按业务分模块，不按 controller / service / repo 横切。任务队列以后再规划，不预建 `celery_app.py`。业务含义见 [business.md](business.md)，技术见 [stack.md](stack.md)。改本文走 `/opsx:propose`。

## 两个核

- **配置核 `agents`**：货架（模型、工具、MCP、技能、记忆方案）只被 Agent 绑定。发布时校验、写快照、铺工作区。
- **运行核 `execution`**：一轮聊天当场拼配置、模型、工具、会话、工作区、记忆，旁路写日志。只有这里允许变重。

`conversations` 是会话资产，不是执行引擎。`admin` 是管理面，不是和核同级的业务。

## 目录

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
│   │   │   │   │   ├── base.py
│   │   │   │   │   ├── s3.py
│   │   │   │   │   └── local.py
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

### infra/

基础设施层：统一管理所有外部数据存储和服务的连接。实现计划见 [infra.md](../backend/boagent/core/infra/infra.md)。

#### database/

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

对象存储（S3/MinIO/本地）。详见 infra.md。

| 文件 | 作用 |
|------|------|
| `base.py` | 抽象基类 |
| `s3.py` | S3/MinIO 实现 |
| `local.py` | 本地文件系统实现（测试用） |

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
