## Context

当前 Agent 编辑页位于 `frontend/apps/web/src/pages/agent-editor.tsx`，以单列表单承载配置。execution 已提供基于 POST 的 draft debug SSE 接口，事件使用统一 envelope，包含 `session_id`、`run_id`、`seq` 和 `kind`。前端尚未消费该流，也没有调试消息模型或独立滚动区域。

本变更需要跨越页面布局、Agent feature 服务层、流式协议解析和局部交互状态。编辑表单与调试会话必须互不污染；调试请求只能执行已保存的 draft spec。服务端负责生成会话标识，前端只能保存并复用服务端返回的 `session_id`。

## Goals / Non-Goals

**Goals:**

- 在 Agent 编辑页提供桌面端左右分屏的配置与调试工作区。
- 新建 Agent 在保存成功获得 `agent_id` 前不可调试，保存后解锁。
- 消费 POST SSE，聚合 AI 文本、reasoning、usage、工具调用、工具结果和运行终态。
- 让调试消息区域独立滚动，并在用户阅读历史消息时暂停自动跟随。
- 首次请求不发送 `session_id`，从服务端事件读取并保存它，后续请求复用同一值。
- 支持取消运行、运行错误、空状态和窄屏布局。

**Non-Goals:**

- 不在前端生成或猜测 `session_id`。
- 不实现会话历史查询、持久化、断点续传、`Last-Event-ID`、事件重放或自动重试。
- 不把未保存的编辑值转换为临时 spec 或隐式触发保存。
- 不实现工具、MCP、Skill 的目录管理和后端装配。
- 不新增服务端 execution 路由。

## Decisions

### 1. 调试区域使用独立局部 hook 和组件树

将 `DebugPanel`、SSE parser、消息 reducer 和 `useDebugSession` 放在 Agent feature 内，编辑页只传入 `agentId`、token 和可选的禁用状态。调试状态不放进 Agent 全局 store，也不与表单的 `values` 共享引用。这样流式更新不会造成整个编辑表单的状态耦合。

备选方案是把所有逻辑直接写入 `agent-editor.tsx`，但会使页面同时承担表单、网络流、消息聚合和滚动管理，难以测试和维护。

### 2. 使用 fetch POST + ReadableStream 解析 SSE

debug API 需要 POST body，浏览器原生 `EventSource` 只能发起 GET，无法携带当前请求体。因此使用 `fetch` 配合 `ReadableStreamDefaultReader` 和 `AbortController`。解析器按 SSE 空行切分事件，读取 `data:` 行并解析 JSON；应支持 chunk 边界落在任意字符位置，并在流结束时处理残留 buffer。

### 3. 服务端生成 session_id，前端只复用

首个请求的 body 只包含当前 `message`。收到首个合法 envelope 后，前端保存其 `session_id`；后续请求才附带这个值。前端绝不调用 UUID 或时间函数生成会话标识。每轮仍清空并更新 `run_id`，且同一流内校验所有事件的 `session_id` 和 `run_id` 一致。

页面刷新不恢复旧会话，清空消息只清除可见消息和本地会话引用，下一次请求重新省略 `session_id`，由服务端重新分配会话。

### 4. 使用 reducer 按协议事件聚合消息

将 SSE 事件转换为调试状态，而不是把每个 delta 渲染为独立气泡。`message.started` 创建 assistant 占位；`message.delta` 按 `message_id` 追加文本并单独处理 reasoning；工具增量按 `tool_call_id` 聚合参数文本，完成和结果事件更新同一工具记录；终态事件结束运行并保留错误或取消状态。未知事件保留运行日志或安全忽略，不阻塞当前流。

### 5. 采用底部跟随判定与未读输出提示

消息 viewport 是唯一垂直滚动容器，输入 composer 是其外部的不可收缩底栏。以滚动底部距离阈值（建议 64px）判定是否跟随：接收新消息前如果用户在底部则滚到底部；如果用户已向上阅读，则只追加数据并显示跳转按钮。用户点击按钮或主动滚回阈值内时恢复跟随并清除未读标记。

不使用“收到新消息就恢复自动滚动”的行为，避免打断用户阅读历史内容。

### 6. 响应式布局在窄屏下改为上下工作区

`lg` 以上使用固定高度的左右分屏，编辑区和调试区分别滚动；窄屏使用上下布局，调试区域保留固定高度和底部 composer。页面外层不能让浏览器滚动代替消息 viewport，否则无法可靠实现暂停跟随。

### 7. 采用按消息种类分派的展示组件

人类、AI、思考、工具调用、工具结果、运行状态和错误分别渲染。思考内容默认折叠；工具调用显示名称、参数片段和状态；工具结果按成功/失败显示；usage 作为本轮辅助信息展示，不冒充普通聊天消息。渲染只使用服务端已提供的安全字段，不显示 prompt、凭据或原始异常堆栈。

## Risks / Trade-offs

- [SSE 网络错误或代理缓冲] → 检查响应状态和 `body`，将解析/网络错误转为可重试的面板状态；沿用后端不支持断点恢复的约束，不自动重放请求。
- [流式 delta 顺序异常或重复] → 按 `message_id`、`tool_call_id` 和 `seq` 聚合，拒绝同一 run 的回退 seq；终态后停止追加到已结束 run。
- [服务端返回跨会话事件] → 首个事件建立 session/run，后续不一致事件标记协议错误并停止渲染该流。
- [大量 token 导致频繁重渲染] → 使用 reducer 单次更新和消息 key，必要时将滚动操作放入 `requestAnimationFrame`；本次不引入虚拟列表。
- [编辑内容与调试内容不一致] → 在调试头部显示“使用最近保存配置”的状态提示，未保存时不自动保存或假装使用草稿表单。
- [移动端高度不足] → 使用最小可用高度、上下布局和独立 viewport；在测试中覆盖窄屏基本交互。

## Migration Plan

1. 增加前端 debug 类型、SSE parser、service/hook、消息组件和滚动逻辑。
2. 将编辑页包裹为 workspace，并保留现有表单字段、保存接口和导航行为。
3. 增加组件、parser、service 和页面交互测试，运行前端类型检查、构建与测试。
4. 发布时无需数据库或后端迁移；若回滚，移除编辑页调试入口即可，已有 Agent 配置接口不受影响。

## Open Questions

- 当前后端可能只在 SSE envelope 中返回 `reasoning_delta`，是否允许 debug 页面展示由后端策略决定；前端按字段存在进行折叠展示。
- 后端工具事件的完整字段在未来扩展前可能不稳定，前端应对可选名称和参数做兼容显示。
