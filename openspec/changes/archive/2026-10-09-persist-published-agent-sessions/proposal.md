## Why

已发布 Agent 的 H5 对话目前只在前端内存中维护消息；刷新页面后历史丢失，后端也不加载前序轮次作为上下文。需要为正式 published 对话建立持久化 Session 和 Turn，使用户能查看并继续历史对话，同时保持 debug 调试数据不进入业务数据库。

## What Changes

- 新增 `sessions` 业务模块，以 Session 管理已发布 Agent 对话，以 Turn 记录每轮 query、answer、状态和 usage。
- 对 published turn 持久化用户输入及最终/部分 Agent 输出；debug turn 不写入会话业务数据。
- 后续 published turn 按当前 Agent 发布版本中的上下文策略，使用同一 Session 中有界的已完成轮次构建上下文，并固定每轮实际使用的 Agent 发布版本。
- 在 Agent 配置中增加上下文历史轮数配置，随 published snapshot 固化；服务端对该配置施加平台硬上限，不能由 Session 或请求方覆盖。
- 为已认证用户提供 Session 列表、详情/历史读取与删除能力；Session 归属和 Agent 访问权限由服务端校验。
- 扩展 published SSE 输入为结构化 query，事件标识使用 `session_id`、`turn_id` 和轮内 `event_seq`；正常完成、失败、取消均持久化终态。
- 禁止同一 Session 存在并行运行的 Turn；用户取消或 SSE 客户端断开时取消 Agent 执行并保留已产生的部分 answer。
- 使用 JSON `query` 与 `answer` 保存结构化内容 blocks；answer 同时记录工具名称、参数、执行结果、状态及耗时，供对话页面展示。

## Capabilities

### New Capabilities
- `published-agent-sessions`: 已发布 Agent 的持久化 Session、Turn、历史上下文、会话查询及取消行为。

### Modified Capabilities
- `agent-turn-api`: published turn 请求和 SSE 信封关联持久化 Session/Turn，并使用结构化 query 与 turn 标识；debug 持续不持久化。
- `agent-runtime-spec`: Agent runtime spec 与 published snapshot 增加上下文历史轮数配置，并约束其默认值、范围和发布固化行为。
- `agent-publishing-versioning`: published snapshot 必须固化已验证的上下文历史轮数配置。

## Impact

- 后端新增 `backend/boagent/modules/sessions/`，包含 ORM、Repository、应用服务、路由和依赖装配；新增 Alembic migration。
- 修改 `backend/boagent/modules/execution/` 的 turn 上下文、published SSE 生命周期和取消处理。
- 修改 `frontend/apps/web/src/features/agents/` 的 published session 状态管理、历史加载、结构化输入/回答和工具调用呈现。
- 同步 `docs/modules/sessions/tables.md`、`docs/modules/sessions/api.md` 以及 OpenSpec 能力规格和测试规范。
- 不新增 Redis、队列或事件溯源依赖；不持久化 token 级 SSE delta，不保存 debug 会话，不支持 turn 重生成或并发执行。
