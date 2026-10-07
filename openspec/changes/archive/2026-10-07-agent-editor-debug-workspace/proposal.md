## Why

Agent 编辑页目前只能配置 Agent，无法在同一工作区直接验证最近保存的行为。用户需要离开编辑页或使用其它入口调试，无法同时观察配置与运行结果；流式输出、工具事件、思考内容和长对话滚动也没有前端承载方式。现在 execution 已提供 draft debug SSE 接口，补齐编辑页接入可以形成配置到验证的闭环。

## What Changes

- 将 Agent 编辑页改为桌面端编辑区与调试区左右分屏的工作区，两个区域独立维护状态和滚动容器。
- 新建 Agent 在保存成功并获得 `agent_id` 前禁用调试；保存后自动解锁，不隐式保存未提交的编辑内容。
- 为编辑页接入 `POST /api/v1/agents/{agent_id}/turn/debug`，使用 fetch 消费 POST SSE，而不是使用 `EventSource`。
- 前端不生成 `session_id`；首次请求省略该字段，保存服务端返回的 `session_id`，后续请求复用该值；每轮 `run_id` 由服务端生成。
- 聚合 `run.started`、AI 消息增量、usage、reasoning、工具调用、工具结果和运行终态事件为可读的调试消息与状态。
- 为人类消息、AI 消息、AI 思考、工具调用、工具结果、运行状态和错误提供不同的显示样式。
- 调试输出自动跟随底部；用户向上阅读时继续接收消息但保持当前视口，并显示跳转到最新消息的向下按钮。
- 支持取消当前调试请求、错误提示和再次发送；不实现会话历史、断点续传或自动重放。
- 在窄屏下将分屏布局调整为可用的上下或分段调试布局，保持输入区固定在调试区域底部。
- 增加前端 SSE 解析、消息聚合、调试服务和核心交互测试。

## Capabilities

### New Capabilities

- `agent-editor-debug-workspace`: Agent 编辑页中的调试工作区、SSE 消费、消息展示和滚动交互。

### Modified Capabilities

- `agent-turn-api`: 明确前端客户端对服务端生成 `session_id` 的复用约束，并补充编辑页调试客户端的消费语义。

## Impact

- 影响 `frontend/apps/web/src/pages/agent-editor.tsx` 及 Agent feature 下新增的调试服务、类型、hook 和组件。
- 复用现有 execution debug SSE API，不新增后端路由；可能需要补充或澄清 API 文档和协议测试。
- 影响前端编辑页布局、局部状态管理和响应式样式，不改变 Agent 配置保存接口。
- 需要使用浏览器 `fetch`、`ReadableStream` 和 `AbortController` 能力；不新增第三方依赖。
