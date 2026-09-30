## Context

当前 BoAgent 已实现 `core/security/password.py` 与 `core/security/jwt.py`，并有 SQLAlchemy 异步数据库、UnitOfWork、`BaseRepository`、统一响应信封和 `AppError` 处理器，但尚无业务账号表、注册/登录路由或 `core/http/deps.py` 的 JWT 依赖。`main.py` 当前只装配基础设施与健康检查路由。

仓库采用模块化单体：业务表、仓储和迁移归所属模块；模块内按 presentation/application/domain/infrastructure 分层；模块间经 `modules/shared.py` 的 public capability 交互；FastAPI 请求路径优先使用异步数据库 API。`docs/modules/users/` 已有用户表和 API 草案。

本变更以已确认账号规则为基础：`user_id` 为用户主键；`username` 必填唯一；`email` 可选且唯一；`nickname` 可选，缺省为 `username`；账号具有服务端控制的 `role`；`status` 使用整数 `0/1`，分别表示未启用/启用。数据库唯一约束是唯一性最终保障，应用层规范化和预查用于友好错误反馈。

## Goals / Non-Goals

**Goals:**

- 新增一个共享 SQLAlchemy Declarative Base 与 Alembic 启动配置/环境，使模块 ORM 可注册到唯一 metadata；业务表模型仍留在各模块 infrastructure，core 不导入 modules。
- 补齐 `core/http/exceptions.py` 的通用 401/403 异常及 `http.md` 契约；JWT Depends 只解析 token，账号状态检查由 users 模块承担。
- 完善请求级 UoW 接入或使用模块 presentation dependency 提供请求 Session，避免各 endpoint 自行开关事务导致不一致。
- 提供用户名密码注册、登录和当前用户 API。
- 新账号默认 `status=1`、`role='user'`；注册成功只返回用户资料，不自动登录，客户端随后调用登录。
- 登录成功签发现有短载荷 access JWT；全站 Depends 解析 token 并验证账号当前仍有效。
- 提供基于服务端当前 role 的可复用 role guard；不新增角色管理 API。
- 遵循项目模块、数据库事务、错误信封、文档和测试规范。

**Non-Goals:**

- 不实现邮箱验证、邮箱登录、OAuth、refresh token、主动登出/令牌撤销、密码找回。
- 不实现用户管理后台、角色/权限 CRUD、复杂 RBAC。
- 不修改现有业务资源的 user_id 归属或逐个加鉴权规则；本变更只建立身份能力与可复用授权边界。
- 不将 role 写入 JWT；请求授权读取当前用户数据，避免角色变更后旧 token 持续携带过期授权。

## Decisions

### D0: 按 BoAgent 模块单体框架组织实现

实施必须遵守 `backend/boagent/modules/modules.md` 与 `.pydev/arch/framework.md`：模块按需建立 presentation、application、infrastructure，只有存在独立业务规则才建立 domain；层间依赖保持 `presentation → application → 本模块 domain/infrastructure/core`。跨模块调用只能由调用方 application 经 `modules/shared.py` 导出的 `PublicXxxCapability` 进入目标模块 public；禁止直接导入对方 public、ORM、repository 或其它内部实现。public 是目标模块稳定的入站端口，不包含 application 编排，不反向调用其它模块。`core` 不得依赖 modules，main 只装配路由。仓储继承 `BaseRepository`，只操作单表、不 commit；HTTP 路径优先用异步 DB API。没有调用方前不创建 `PublicUsersCapability` 或修改 `shared.py`。

该用户注册、登录、当前用户均属于单个 `users` 业务模块，因此不另建 `auth` 模块，也不把用户 ORM 放进 `core`。

### D1: 由单一 users 业务模块同时承载账号与本地认证用例

用户账号与本地凭据具有同一生命周期，注册、登录和基础资料查询首版紧密耦合，故放在 `modules/users`，避免拆出只有单一数据依赖且互相调用的 auth 模块。模块按实际内容建立 `presentation/`、`application/`、`infrastructure/`；只有存在纯领域规则时才新增 `domain/`。跨模块查询用户身份时提供 `PublicUsersCapability` 并从 `modules/shared.py` 导出；core 不反向依赖业务模块。

备选：单独的 auth 与 users 模块。暂不采用，因为首版认证只操作同一用户聚合，拆分会增加模块间端口和事务编排而无清晰独立生命周期。

### D2: 固定用户表字段和标识规则

`users` 表使用 `user_id` 主键（由 `new_id('user')` 生成）、`username`、可空 `email`、`password_hash`、`nickname`、`role`、整型 `status`、`created_at`、`updated_at`、可空 `deleted_at`。用户名和非空邮箱保存前去首尾空格并转小写；昵称不要求唯一，未传时使用规范化 username。密码只存 `core/security/password.py` 生成的哈希。

用户名与邮箱分别使用数据库唯一约束/唯一索引，`user_id` 使用主键索引。角色管理列表若本次提供查询则使用复合索引 `(role, status, deleted_at)`；若仅提供认证且不提供列表查询，不创建没有实际查询路径的该复合索引。低选择性的 `status`、`deleted_at` 不单独索引。软删除账号保留唯一标识，不允许重复注册复用。

备选：软删除释放用户名/邮箱唯一性。暂不采用，因为跨数据库部分唯一索引实现差异大，且账号恢复/身份归属容易产生歧义；将来明确产品需求时再设计。

### D3: 账号状态与角色由服务端管理

`status=0` 表示未启用，`status=1` 表示启用；只允许这两个值。新注册账号默认 `status=1`、`role='user'`。只有启用且未软删除的用户可以成功登录并通过当前用户鉴权。请求体不得接受 `role`、`status`、`user_id`、`password_hash`。管理员创建与角色变更不开放给普通注册接口，初始管理员通过受控的运维流程创建。

`role` 不写入 JWT。鉴权在验证 JWT 得到 user_id 后从数据库读取当前账号状态与角色，避免账号禁用或角色调整后旧 access token 仍可使用原权限。

备选：将 role 放进 access JWT。拒绝，因为短期 token 仍有授权过期窗口，且当前用户检查本就要访问用户状态。

### D4: 注册默认启用但不自动登录

新注册用户由服务端设置 `status=1` 和 `role='user'`，可在注册成功后立即使用用户名密码登录。注册 endpoint 只返回用户公开资料，不返回 JWT；客户端显式登录后获取 token，职责与 API 语义清晰。邮箱可选保存，不进行邮箱验证，也不能作为登录标识。初始管理员通过独立的受控运维流程创建，不在公开注册流程赋权。

### D5: 全站 HTTP Depends 负责 token 解析，用户模块负责账号解析

`core/http/deps.py` 只从 Authorization Bearer 头提取 JWT 并调用 core security 得到 user_id，不导入用户 ORM 或业务模块。用户模块在 `/me` 和需要真实用户/角色的用例中，通过本模块 application service 查询账号有效性。认证缺失/无效/过期统一映射为 401；已认证但账号禁用或已删除映射为 403（用户不存在的身份按未认证处理）。可复用的 role guard 放在 users `presentation/deps.py`，服务端读取当前角色并按调用方给定的允许角色校验。该 guard 只为确实有角色差异的模块路由按需使用，不代表本次增加角色管理 API。`PublicUsersCapability` 仅在其它模块确有跨模块用户能力调用时增加。

备选：core Depends 内查用户数据库。拒绝，因为这会让横切 HTTP core 依赖具体业务表，违反 core 不 import modules 的架构约束。


### D6: 以数据库唯一约束兜底并发注册冲突

应用层先检查规范化后的 username/email 是否占用，以返回明确冲突错误；写入时依赖唯一约束处理并发竞态，并将已识别的约束冲突转换为稳定 409 业务错误。仓储只做单表访问，不提交事务；提交/回滚由请求 UoW 管理。异步请求路径使用异步 repo 方法。

### D7: access token 复用现有实现

access token 调用 `create_access_token(user_id)` 和 `parse_access_token(token)`，不引入第二套 JWT 实现，不在 token 增加角色。过期与签名配置继续由 core Settings 管理。本变更不承诺 refresh token、登出撤销或密码找回；账号禁用/软删除可通过每次受保护请求的用户有效性校验即时阻断 access token。

### D8: 按模块单体约束实现用户认证

模块新增部分严格遵循 `backend/boagent/modules/modules.md` 与 `.pydev/arch/framework.md` 的模块化单体约束。每个模块按实际内容使用 `presentation/`、`application/`、`domain/`、`infrastructure/`，没有内容的层不创建；依赖方向为 `presentation → application → 本模块 domain/infrastructure/core`。模块间仅允许 `A.application → modules.shared 中导出的 PublicXxxCapability → B.public`，禁止直接导入对方 `public.py`、repository、ORM 或任意内部目录。`public.py` 作为入站端口，只暴露稳定能力，主要用于查询，不导入本模块 presentation/application、不调用其他模块 public、不承载应用编排。`core` 不得导入 `modules`；模块可以使用 core 的 DB/UoW、安全和 HTTP 基础能力。仓储继承 `BaseRepository`、只访问单表、不 commit；应用服务编排用例，HTTP 路径优先异步 API。

本变更的注册、登录和当前用户用例属于 `users` 模块；核心 `core/http/deps.py` 只解析 access token 得到 user_id，不查询用户 ORM。若其它业务模块需要读取用户资料或校验用户状态，通过 `modules/shared.py` 暴露的 `PublicUsersCapability`，而非直接跨模块调用。会话表不属于本次范围，不另建空 auth 模块或预设层级。

### D9: 请求级事务按响应状态码收尾，中间件用纯 ASGI 实现

`core/middleware/session.py` 不用 `BaseHTTPMiddleware`：它把下游调用放进 Starlette 的 portal 线程，异步 `AsyncSession`（绑定事件循环）跨不过这个边界。改为纯 ASGI 中间件，直接包住 `app(scope, receive, send)`，并在 `send` 上拦截 `http.response.start` 记录状态码。

提交判据是**状态码**而非异常：业务失败抛的是 `AppError`，在到达本中间件前已被 `core/http/handlers` 转成 4xx/5xx 响应，`except` 分支看不到这些异常。因此 `status < 400` 才 `acommit()`，否则 `arollback()`；真出现 handler 也没接住的异常时，`except` 分支兜底回滚后再向上抛。`finally` 里始终 `close()` 归还连接。

备选：用异常判断 commit/rollback。拒绝，因为会让所有业务错误路径（冲突、校验失败、未授权）落入 commit 分支，把失败请求的部分写入提交掉。

## Risks / Trade-offs

- ORM/Alembic metadata 需保证迁移入口可导入业务模型，但 core 常驻代码不 import modules；迁移文件只保留 DDL。
- 每个受保护请求都解析 JWT 得到 user_id；需要确认用户有效性时通过 users 模块查库，增加一次数据库读取；用户行主键索引可满足该查询。以后有明确性能证据再考虑短 TTL 缓存，并定义失效策略。
- 大小写规范化必须与数据库唯一比较语义一致；实现要固定规范化结果并验证目标 MySQL 与 SQLite 测试行为。
- 默认管理员引导若处理不当可能形成固定凭据风险；不得把默认密码写入代码、迁移或日志，应使用受控一次性初始化流程/安全配置。
- 迁移需考虑目标数据库和 Alembic metadata/import 约定；回滚只能移除新增 users 表，不涉及现有用户数据迁移。
- 注册 API 和 role 信息可能成为账号枚举/权限提升入口；登录错误不得泄漏用户名是否存在，role/status 只能服务端赋值，密码与 token 不写日志。


## Migration Plan

- 新增业务 ORM Base/metadata 的唯一入口，不包含业务字段；users ORM 位于模块 infrastructure。Alembic env 显式加载所需 metadata 和模型，migration 文件只包含 schema DDL。
- 补齐 Alembic 所需依赖与最小配置/环境入口，按现有按日 migration 命名规则生成 users migration；在 SQLite 测试升级/降级及元数据发现。
- 补充 core/http 的 UnauthorizedError/ForbiddenError 和响应码契约；`deps.py` 只解析 Bearer access token，用户有效性由 users 模块读取。
- 将请求事务接入遵循数据库规范的请求级 UoW 生命周期，保证提交、回滚、关闭；users presentation dependency 从 `request.state.uow` 装配 repository/service，不在 endpoint 自行 commit。
- 完成模块 service/router、迁移与用例测试，再运行导入检查、项目规范检查与全量非集成测试。

回滚：回滚新增迁移并移除新增路由/模块；本变更不改既有数据表。部署后若已有用户数据，回滚前需先备份并确认是否允许删除 users 数据。

## Open Questions

- 初始管理员使用何种一次性、受控的运维命令创建？
- 邮箱验证后续实现时采用验证链接还是验证码、邮件服务由什么组件发送；本次 email 仅保存，不验证也不用于登录。
- `/register`、`/login`、`/me` 的前缀固定为 `/api/v1/users`。
