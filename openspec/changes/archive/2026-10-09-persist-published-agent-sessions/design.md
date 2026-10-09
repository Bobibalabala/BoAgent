## Context

当前 `execution` 模块提供 debug 与 published 两条 SSE 路径。请求可携带 `session_id`、`turn_id`，但 session 只作为事件关联标识；`ContextManager` 不读取历史，前端 `usePublishedSession` 将消息保存在 React 状态中，页面刷新后丢失。SSE 使用 `run_id` 标识运行，运行结束的 `message.completed` 尚未提供服务端聚合的完整内容。项目架构已明确 `sessions` 是会话资产、`execution` 是运行核；业务模块按整洁架构分层，表和 API 设计须维护在 `docs/modules/<name>/`，数据库访问使用异步 ORM/repository 与请求级 UoW。

本变更仅覆盖已发布 Agent 正式对话的持久化与恢复历史。debug 仍是即时执行，不创建或写入业务 Session/Turn。现有 Agent 发布快照含版本标识，Turn 必须固定执行时的发布版本，不能依赖之后变化的 Agent 当前配置。

## Goals / Non-Goals

**Goals:**

- 持久化 published Agent 的 Session 与 Turn，支持历史查询、刷新恢复和继续对话。
- 以 `query`、`answer` JSON 保存多模态可扩展的内容 blocks；answer 可携带工具调用名称、参数、结果、状态和耗时。
- 在每个 Turn 中记录 `agent_version_id`、`turn_index`、状态、usage、错误和生命周期时间。
- 每个 Session 至多一个 running Turn；用户取消或流连接断开即取消该 Agent 执行，保存部分回答并记录 cancelled。
- 只持久化最终/部分聚合结果与生命周期数据，不存储每个 token 的 SSE delta，不引入 Redis/队列。
- 以服务端历史构建后续轮次上下文，确保只使用同一 Session 中已完成的历史 Turn。
- Agent 配置中的 `context.history_turns` 控制最多注入的历史 completed Turn 数；该配置在 published snapshot 中固化，服务端平台硬上限不能被请求方覆盖。

**Non-Goals:**

- 不持久化 debug 执行，不支持 turn 重生成、编辑、分支或并发。
- 不实现 token 级事件回放、SSE 断线续传、后台继续执行或分布式任务恢复。
- 不增加 `conversation`、`run`、通用 `message` 概念；不增加 `input_text`、`schema_version`、`retryable`。
- 不设置历史保留期限，不实现附件上传/存储能力；query 的 file/image block 只定义可扩展的引用形状，实际附件能力另行设计。

## Decisions

### 以 Session 和 Turn 作为唯二持久化业务实体

新增 `sessions` 模块，关系表为 `boagent_sessions` 与 `boagent_turns`。Session 表示一个用户与某个 Agent 的正式对话；Turn 表示一次 query 和对应 answer。Turn 包含 `session_id`、`agent_id`、`agent_version_id`、`turn_index`、状态、`query` JSON、`answer` JSON、`usage` JSON、`error_code`、`error_message` 和时间字段。Session 对 `owner_id`、`agent_id` 做归属关联，并维护更新时间/最近轮次信息。使用项目已有关系数据库和 Alembic，不引入独立消息存储。

**替代方案：**把整段 transcript 存成 Session 的 JSON。未采用，因为单轮状态、顺序、错误、usage 和索引查询都需要独立更新，且完整覆写容易产生并发丢失。

### JSON 内容使用 blocks；当前不放 schema_version

`query` JSON 形如 `{ "blocks": [{"type":"text","text":"..."}] }`；`answer` JSON 形如 `{ "blocks": [...], "tool_calls": [...] }`。文本、图片和文件引用通过 block 类型区分。第一版不存 `input_text`，避免重复事实数据；需要列表摘要时从 query 派生，当前不添加冗余列。answer 的工具调用记录名称、参数、结果、状态和耗时，前端在回答中显示工具及结果详情。代码对缺失的可选字段使用空集合/空结果兼容。

**替代方案：**使用纯文本 query/answer 并另加图片、文件列。未采用，因为输入类型增长会不断改变表结构，且无法保真保留混合顺序。

### Published 执行生命周期编排持久化；debug 保持无副作用

published 请求先校验 Agent 和 Session，创建 running Turn 并保存 query，然后读取该 Session 的已完成历史、执行发布快照并通过 SSE 发送事件。服务端内存聚合 answer、工具调用和 usage；结束、失败或取消时保存终态。debug 路径继续运行 draft spec，不创建 Session/Turn，不写对话资产。应用层通过 `sessions` 的 Capability 与会话模块交互，不直接跨模块访问其 ORM 或 Repository。

**替代方案：**在通用 SSE 中间件或 ORM hook 自动保存。未采用，因为持久化策略取决于 published/debug 模式、Agent 版本、会话权限及运行结果，属于 execution 用例编排而不是协议或存储钩子职责。

### 单 Session 顺序执行并用 turn_index 固化顺序

同一 Session 只能有一个 running Turn。后端对重复/并行请求拒绝并返回稳定的 `session_busy` 错误；前端也在请求期间禁用发送控件。新 Turn 在事务内分配从 1 开始递增的 `turn_index`，并以 `(session_id, turn_index)` 唯一约束确保顺序。客户端提供的 `turn_id` 用于请求幂等；相同 turn_id 的重复请求不得重复执行。SSE 事件信封使用 `turn_id`、`session_id`、轮内 `event_seq`，移除 `run_id`；生命周期事件统一使用 `turn.started`、`turn.completed`、`turn.failed` 和 `turn.cancelled`。

**替代方案：**仅靠前端禁用发送或按时间戳排序。未采用，因为多个标签页/重试可绕过前端，时间戳也不是明确的业务顺序。

### 取消即停止执行，终态保存部分结果

显式取消与客户端断开都会取消当前 Agent runtime；Turn 标记 `cancelled`，保存已聚合的部分 answer、已完成的工具调用以及已知 usage。Agent/模型/工具异常导致无法完成时标记 `failed`，使用稳定 `error_code` 和安全、面向用户的 `error_message`；不存 `retryable`。取消事件只在连接仍可写时发送，不假设断线后仍可通知客户端。

**替代方案：**客户端断开后将执行转为后台继续。未采用，因为当前没有队列、后台任务状态或重连查询机制，可能产生无主任务和不可见费用。

### 历史上下文只取已完成 Turn 并以发布快照固定行为

执行下一轮时，读取当前 published spec 中的 `agent_config.context.history_turns`。该值表示最多注入同一 Session 最近多少个 completed Turn，允许 `0` 表示无历史；缺省时使用平台默认值 `10`，实际值不得超过平台硬上限 `50`。按 `turn_index` 读取并转换已完成 query/answer，按有界策略放入 Agent context。失败/取消 Turn 保留在历史 UI，但不加入模型上下文。每轮按其固定的 `agent_version_id` 记录来源；新轮次执行当前已启用的 published 版本。debug 使用 draft 配置，但不读取持久化 Session 历史。

**替代方案：**把历史轮数放在 Session 或由请求方传入。未采用，因为上下文窗口是 Agent 行为配置，必须随发布版本稳定；请求方不应任意改变 Agent 的上下文策略。

### 查询 API 与前端以 Session 为入口

提供当前用户的 Session 列表、单 Session 详情（含分页/有界 Turn 历史）和删除接口；列表和详情均校验 owner，Session 删除采用软删除并隐藏后续读取。published H5 页面以服务端历史初始化状态，发送成功后通过 SSE 实时渲染，刷新后重新读取。Session 标题初版采用首条 query 的文本摘要，不调用 LLM。

**替代方案：**只在进入 H5 时从浏览器 localStorage 恢复。未采用，因为无法跨设备、服务端不能用于上下文，也不具备服务端权限控制和可靠持久化。

## Risks / Trade-offs

- 长时间 SSE 请求跨越多个数据库事务边界：创建 Turn 与结束更新必须使用独立、短事务，不能让请求级 UoW 持有事务覆盖整个模型流；通过应用层独立 UoW/Session 操作并测试取消、失败路径缓解。
- 进程崩溃可能遗留 `running` Turn：本方案不恢复执行；需提供读取时的过期运行判定/标记策略或在启动清理超时 Turn。第一版根据明确的运行超时阈值将遗留 Turn 标记 failed，避免永久阻塞 Session。
- `answer` JSON 保存工具参数和结果可能包含敏感信息：只存 Agent 运行确实需要展示/上下文使用的数据；错误信息脱敏；访问按 Session owner 授权；后续可补充字段级过滤。
- 发布版本关联可能遇到旧版本数据清理：发布版本需要在历史 Turn 引用期间保留，或将必要的版本标识/展示快照复制到 Turn；实现前核对当前 Agent 发布删除行为。
- SQLite/MySQL 对 JSON 查询、唯一约束和锁行为有差异：关键并发保护需要数据库约束配合应用事务，并在项目支持的数据库测试路径上验证。
- 当前运行时尚未真正支持工具/MCP/技能：本次规格要求保留 tool_calls 结构和前端呈现能力，但没有工具事件时为空数组，不宣称工具执行能力已交付。

## Migration Plan

1. 新增 sessions/turns 表和索引；无需迁移现有对话数据，因为现有对话未持久化。
2. 部署后端 schema/API 与 execution 持久化流程；旧的 published SSE 消费者与新事件信封需同步发布，`run_id` 改为 `turn_id` 属于 API 协议变更。
3. 部署前端历史读取与结构化 query/answer 渲染。
4. 回滚时先回滚前端，再回滚后端应用；保留数据库表和已有数据，避免破坏用户历史。删除表仅作为明确的数据清理操作，不纳入常规回滚。

## Open Questions

- 首版历史上下文上限、Session 列表分页大小和查询响应上限需由实现采用明确默认值并记录在 API 文档。
- 现有发布版本是否存在删除/清理操作需要核实；历史 Turn 依赖的版本必须保留或复制最小快照信息。
- 当前所有已认证用户是否都允许执行任意 enabled 的 published Agent，需沿用现有 execution 授权规则，不扩大权限范围。
