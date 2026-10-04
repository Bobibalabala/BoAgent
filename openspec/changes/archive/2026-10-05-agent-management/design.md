## Context

当前仓库是 FastAPI 模块化单体。`models` 模块已经保存可供 Agent 引用的模型目录，`core/aicore/agent` 只负责根据运行时配置创建底层 Agent，不读取业务 ORM。项目要求模块仓储复用 `boagent.core.infra.database` 的异步 Session、UnitOfWork 和 BaseRepository，并由应用服务编排业务规则；仓储不提交事务。

本变更新增 `agents` 配置模块，但只覆盖 Agent 的编辑态。`boagent_agents` 是可持续编辑的当前配置，不是未来发布态快照。后续发布功能必须从它生成不可变快照，执行态只使用快照；本次不提前创建发布表或执行表。

## Goals / Non-Goals

**Goals:**

- 保存 Agent 身份、所属用户、编辑态生命周期状态和完整可编辑配置。
- 提供普通用户隔离、管理员全量管理、分页列表、名称/描述模糊搜索和名称默认排序。
- 提供创建、详情、更新、复制、归档、软删除等管理能力。
- 让任何编辑行为把状态恢复为 `draft`，并保留 `published` 作为未来状态值。
- 将模型参数和 Agent 参数保存为受 schema 校验的 JSON 对象，将工具、MCP、Skill 绑定保存为 ID JSON 列表。
- 使用异步数据库 API；若通用数据库层确实缺少分页等可复用能力，先在 core 数据库层补充并测试，再由 Agent 模块使用。

**Non-Goals:**

- 不实现发布、发布校验、发布快照或版本历史。
- 不实现执行态、对话、运行时 Agent 初始化或模型禁用后的运行提示。
- 不实现分享和共享权限。
- 不实现工具、MCP、Skill 的管理或资源存在性校验；本次只保存其 ID 列表。
- 不实现跨模块级联软删除历史执行记录和会话；相关模块存在后再定义由谁负责级联。

## Decisions

### 1. 单表保存编辑态配置

创建 `boagent_agents`，将 `model_id`、`model_config`、`agent_config`、`system_prompt`、`tool_ids`、`mcp_ids` 和 `skill_ids` 直接作为当前编辑态字段。这样编辑页可以原子地读写一个配置聚合，也避免为尚未具备独立生命周期的配置拆出多个表。

`model_id` 允许为空，以支持先创建空白草稿；发布前的必填和资源有效性校验留给未来发布用例。JSON 字段默认分别为 `{}`、`{}`、`[]`、`[]`、`[]`，API schema 对已知参数类型和边界做校验。

### 2. 状态与修改规则

`status` 使用受应用层约束的字符串值 `draft`、`published`、`archived`。创建为 `draft`；更新任意可编辑字段都把状态设为 `draft`；本次不暴露发布接口。归档使用资源动作接口，归档记录仍可由详情或列表按明确的管理筛选读取，但默认正常列表排除 `archived` 和软删除记录，恢复能力不纳入本次范围。

### 3. 权限在应用服务中判定

路由通过现有鉴权依赖获得当前用户。服务层接收用户身份和管理员标识：普通用户的每个读取和写入都带 `owner_id = current_user.user_id`，管理员可跨所有者操作。仓储只负责按传入条件查询，不自行解析 JWT 或角色。

### 4. 自定义 Agent 仓储与通用数据库层复用

Agent ORM 的主键命名为 `agent_id`，与现有表的 `model_id`、`user_id` 风格一致。因此不能假设 BaseRepository 的通用 `list_by_ids` 能直接使用名为 `id` 的属性；AgentRepository 应继承现有 BaseRepository，并实现基于 `agent_id` 的自定义异步查询、筛选、排序、分页和软删除查询。不得为了单个模块修改已有 ID 命名约定。

列表查询可在 AgentRepository 内使用单表 `select`，返回项目定义的分页结果；应用服务负责把 ORM 转为响应 schema。若检查发现 core 目前没有可复用的分页结果/参数抽象，新增最小的通用分页能力到 `boagent.core.infra.database`，并补充同步/异步测试，不能在 Agent 模块复制一套数据库事务或 Session 管理器。

### 5. 事务边界

HTTP 请求使用现有请求级 UoW；Agent service 和 repository 只使用注入的 AsyncSession，不调用 commit、rollback 或 close。复制、更新、归档和软删除均是单表写操作，由现有 UoW 在请求结束时提交或回滚。创建副本时生成新的 ID 和时间戳，owner 使用执行复制操作的用户。

### 6. API 资源与副作用动作

资源前缀为 `/api/v1/agents`。使用 `GET /` 列表、`POST /` 创建、`GET /{agent_id}` 详情、`PATCH /{agent_id}` 更新、`DELETE /{agent_id}` 软删除；复制和归档分别使用 `POST /{agent_id}/duplicate` 与 `POST /{agent_id}/archive`。普通用户和管理员共用资源路由，通过服务权限范围区分行为，不新增分享路由。

### 7. 复制配置

复制只复制编辑态配置和 ID 列表，不复制原 Agent 的主键、owner、时间戳、软删除时间或未来发布身份。名称使用 `原名称-复制版`；若重复，服务层追加递增后缀以避免同一用户下的名称冲突（是否强制唯一由实现时的 API 规则确定，首版不依赖数据库全局唯一约束）。副本状态始终为 `draft`。

## Risks / Trade-offs

- [JSON 配置缺乏数据库级结构约束] → 在 Pydantic request schema 中限制允许字段、类型和范围；发布时再执行完整能力校验。
- [ID 列表引用资源可能失效] → 本次只保存引用，不做运行校验；未来发布流程统一检查模型、工具、MCP、Skill 的可用性。
- [编辑已发布 Agent 会丢失 published 状态] → 这是预期的编辑态语义；未来发布快照必须独立保存，不能把主表当作冻结版本。
- [管理员跨 owner 操作容易越权] → 所有 service 用例显式接收 actor 身份，普通用户查询条件强制包含 owner_id，并用无权限/不存在统一错误策略避免泄露。
- [软删除后的历史数据级联尚未存在] → 本次仅软删除 Agent；未来 execution/conversations 模块需在其规格中定义按 agent_id 的保留或软删除策略。
- [名称排序受数据库大小写和本地化规则影响] → 首版定义按数据库 `name ASC` 排序并提供稳定的 `agent_id` 次排序；更复杂的自然排序另行设计。

## Migration Plan

1. 添加 Agent 表 ORM、模块文档、Alembic migration 和非集成测试。
2. 部署迁移后再启用 Agent 路由；现有表和数据不受影响。
3. 回滚时先停用 Agent 路由，再回滚 migration；不涉及既有表数据迁移。
4. 后续发布态变更以新 OpenSpec 变更添加快照表，不修改本次编辑态数据的语义。

## Open Questions

- 是否要求同一 `owner_id` 下 Agent 名称唯一；本次设计不强制数据库唯一约束。
- 归档记录是否需要首版恢复操作；当前不纳入实现。
- 允许的 `model_config` 和 `agent_config` 参数清单及每个参数范围，需要结合现有 aicore 模型协议最终确定；schema 应拒绝未知或非法值。
