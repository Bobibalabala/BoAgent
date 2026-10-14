# 模块化单体

一个 FastAPI 进程，按**业务**竖切模块。`core/` 是进程底座，生意只在 `modules/<name>/`。

每个模块按**整洁架构**分层：表现、应用、领域、基础设施。依赖朝里，外层可以调内层，内层不认外层。用文件夹标层，没有内容的层不要建。不给每个仓储先写接口，不预建空的 `ports/`。跨模块端口是 `public.py` 的 `PublicXxxCapability`。

业务见 [business.md](../../../docs/business.md)。每个模块的表和 API 从 [_template](../../../docs/modules/_template/) 复制到 `docs/modules/<name>/`，和代码、迁移同一份提交。

## 什么算一个模块

一块人对得上的生意，能说清管什么、不管什么。不是「所有列表接口」或「所有 ORM」。

- 通常有自己的路由前缀和表。没有表就不建 `infrastructure/`。
- 不要预建空模块。开做再从模板建目录。
- `agents` 是配置核，`execution` 是运行核。`sessions` 是会话资产，`admin` 是管理面，都不是第三套引擎。

测试：`backend/tests/modules/<name>/`。前端对面：`frontend/apps/web/src/features/<name>/`。

## 目录

```
modules/
├── shared.py                 # 外模块 application 的唯一入口
└── <name>/
    ├── public.py             # 有跨模块（或本模块也要复用的）端口才建
    ├── presentation/
    │   ├── router.py
    │   ├── deps.py
    │   ├── middleware.py
    │   └── schemas.py
    ├── application/
    │   └── service.py
    ├── domain/               # 有独立规则才建
    └── infrastructure/       # 有表才建
        ├── repo.py
        └── orm.py
```

| 何时建 | 建什么 |
|--------|--------|
| 每个有 HTTP 的模块 | `presentation/`、`application/` |
| 有本模块表 | `infrastructure/` |
| 有不依赖 HTTP/ORM 的规则 | `domain/` |
| 外模块会用，或外模块和本模块都会用同一能力 | `public.py`，类名写入 `shared.py` |

CRUD 不必硬造 `domain/`。运行核变厚再加。

## 各层做什么（整洁架构）

依赖只朝里：

```
表现层 presentation          入站适配器：HTTP / WebSocket
        ↓
应用层 application           用例：编排「这件事怎么完成」
        ↓
领域层 domain                规则与实体：不认框架
        ↓
基础设施层 infrastructure    出站适配器：本模块表、本模块 IO
```

| 层 | 作用 | 不管什么 |
|----|------|----------|
| 表现层 | 把协议（HTTP、WebSocket）转成对本模块 application 的调用，再把结果交给信封。路径、校验入参、模块中间层（Depends）在这里。 | 业务规则、SQL、跨模块编排 |
| 应用层 | 一个用例一条方法。决定先校验什么、调本模块谁、要不要经 `shared` 问别的模块。 | 路由、Header、ORM 细节、拼 JSON 信封 |
| 领域层 | 本模块真正的规则和实体，换掉 FastAPI / SQLAlchemy 仍然成立。 | HTTP、Session、外模块、`core` |
| 基础设施层 | 把领域/应用要的持久化落到本模块表上。repo 查询和 `add`，不 `commit`。 | 用例顺序、HTTP、改别人的表 |

`public.py` 不是第五层，是**给其它模块的入站端口**（本模块也可复用）：只碰本模块领域和基础设施，不碰表现层和应用层。外模块的应用层经 `shared` 调它，相当于从另一扇门进到本模块下层，不走 HTTP。

表现层只对应用层说话；应用层可以碰领域、基础设施和 `core`，跨模块只走 `shared`。领域不认外面任何一层。基础设施不回调应用层。

## 谁可以调谁

```
本模块 HTTP:
  presentation → application → 本模块 domain / infrastructure / core
                             ↘ 本模块 PublicXxxCapability（可选）

跨模块:
  A.application → shared → B 的 PublicXxxCapability → B 的 domain / infrastructure
```

| 谁 | 可以碰 | 不可以碰 |
|----|--------|----------|
| `presentation/` | 本模块 `application/` | `public`、`infrastructure`、`shared`、外模块 |
| `application/` | 本模块 `domain/`、`infrastructure/`、`core/`、本模块 `public.py`；跨模块只 `modules.shared` | 对方的 `public.py` / repo / orm、对方任意目录 |
| `public.py` | 本模块 `domain/`、`infrastructure/`；需要时 `core/clients`、`core/security` | 本模块 `presentation/`、`application/`、`shared`、任何外模块、`core/http`、`core/middleware` |
| `domain/` | 无框架、无外模块 | `presentation`、`application`、`public`、`infrastructure`、`shared`、FastAPI、ORM |
| `infrastructure/` | 本模块表、传入的 Session | 回调 `application` / `public`；自己 `commit` |
| `shared.py` | 各模块 `public.py` 里的 Capability 类 | 业务逻辑 |

`core` 不 import `modules`。`main.py` 只 `include_router`。

`PublicXxxCapability` 不 import application，所以 `shared.py` 可以顶层汇总这些类，不会绕回任何 application。

## 表现层（HTTP）

没有外层 `app/api/`。表现层就是本模块 `presentation/`。

- `router.py`：路径、校验入口、调 service、返回 data。不写 SQL、不拼信封。
- `deps.py`：从 `request.state.uow` 取 Session，装配本模块 service / repo。
- `middleware.py`：本模块中间层（只要管理员、模块限流、模块审计）。函数挂在 `APIRouter(dependencies=[...])`。不要 `app.add_middleware`，也不要写进 `core/middleware`。没有这类需求可以不建。
- `schemas.py`：请求 / 响应 body（信封里的 `data`）。

```
core 中间件     request_id / CORS / UoW
core Depends    JWT → user_id（登录 / 注册挂在没有这层的 router）
本模块 middleware  只要管理员、模块限流、模块审计
路由 Depends    例外
endpoint        → 本模块 application/service
```

全站鉴权、全站限流在 `core/http`，不要写进模块。

## 应用层

`application/service.py` 一个类一组用例，方法是动词。

- 本模块数据：直接用 `domain/`、`repo`，或调本模块 `PublicXxxCapability`。不是只能走 `public`。
- 其它模块：只 `from boagent.modules.shared import PublicToolsCapability`。
- 只在本模块用的创建、更新、删除、编排：留在 service，不要塞进 `public`。
- 两边都会用的查询：只写在 Capability 里，service 调它，不要 service 一套、public 再一套。

## public（端口）

目的：让**其它模块**能用本模块一部分能力。本模块 application 也可以调，但不是它的唯一入口。

放什么：

| 放 | 不放 |
|----|------|
| 只有外模块会用的（如按 `tool_id` 查工具是否存在） | 只在本模块 HTTP / service 里用的写操作和编排 |
| 外模块和本模块都会用的（如按 id 取只读详情） | |

怎么写：每个模块一个类，`Public` + 目录名 PascalCase + `Capability`。能力用**类方法**。`session` 由调用方传入。返回只读结构，不返回 ORM。鉴权由调用方 application 负责。

```python
class PublicToolsCapability:
    """Tools 模块端口：外模块使用，本模块也可复用。"""

    @classmethod
    def get_brief(
        cls,
        session: Session,
        tool_id: str,
    ) -> ToolBrief:
        ...
```

`shared.py` 只导出类：

```python
from boagent.modules.tools.public import PublicToolsCapability

__all__ = [
    'PublicToolsCapability',
]
```

外模块：`from boagent.modules.shared import PublicToolsCapability`。  
本模块 application：可 `from boagent.modules.tools.public import PublicToolsCapability`。  
外模块禁止 `from boagent.modules.tools.public import ...`。

`public` 只针对本模块功能，不会出现 `ToolService` 这类 application 类型，也不会去问别的模块。跨模块问人的是 **A 的 application**，问到的是 **B 的 Capability → B 的下层**。

## 和 core

模块用核心，不复制核心。

| 需要 | 从哪取 |
|------|--------|
| 配置 | 一般不读 `settings`，用已造好的客户端 / Session |
| 数据库 | `request.state.uow.session`；仓库不 `commit` |
| 密码 / JWT / 字段加密 | `core/security` |
| Redis / S3 | `core/clients` |
| 错误 | 抛 `core/http/exceptions`，或本模块先定义再在 handlers 登记 |

### 对象存储前缀

模块需要使用对象存储时，由本模块 `domain/` 维护自己的命名空间：用枚举记录稳定的前缀，并用领域内的 Key 生成方法拼出完整对象 Key。不要在业务代码中散落手写前缀，也不要让 `domain/` 依赖 S3、`boto3` 或其他基础设施。

- 每个模块只拥有自己的一级前缀，模块之间不得重复或直接使用对方前缀。
- 对象存储读写由应用层通过 `core` 提供的客户端完成；存储客户端只负责通用读写，不感知业务模块。
- 数据库只保存最终的 `object_key`，不保存 `bucket`；桶由业务模块统一定义，默认使用 `boagent`。模块需要使用其他桶时，应在模块内明确配置，不要把桶名散落在业务代码中。
- 跨模块对象由一个模块明确负责命名和生命周期，其他模块通过端口使用。

例如：`agents/domain/storage_keys.py` 定义 `AgentStoragePrefix` 和 `AgentObjectKey`，应用层调用 `AgentObjectKey` 生成 Key 后，再使用 `core` 的 S3 客户端读写。业务模块可以在自己的领域配置文件中定义所用 Bucket；数据库只记录生成后的对象 Key。

## 开一个新模块

1. 复制 `docs/modules/_template/` → `docs/modules/<name>/`，写表和 API。
2. 建 `presentation/`、`application/`；有表加 `infrastructure/`；有独立领域规则加 `domain/`。
3. 有外模块要用、或本模块也要复用同一端口时：加 `public.py`（`Public<名>Capability`），类名写入 `shared.py`。
4. `main.py` `include_router`（登录类接口不要挂全站鉴权）。
5. 测试放 `tests/modules/<name>/`；前端要对面再开 `features/<name>/`。
6. 改表或改 API：文档、迁移（[alembic.md](../../alembic/alembic.md)）、代码同一份提交。
