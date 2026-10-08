## Why

已发布且启用的 Agent 已经具备正式的 `turn/stream` 对话接口，但当前前端只有编辑器内的 draft 调试面板，用户无法从 Agent 列表直接体验正式版本，也无法查看如何通过 API 调用 Agent。需要提供一个面向已登录工作台用户的独立 H5 对话入口，并将 H5 与 API 调用方式集中呈现。

本次先实现方案 A：仅支持当前登录用户使用，不引入匿名分享、公开链接或 API Key；方案 B 作为后续独立变更。

## What Changes

- 在 Agent 卡片和列表中增加“调用”入口。
- 增加调用方式弹窗，提供：
  - H5 对话：在新浏览器页签打开正式对话页面。
  - API 调用：展示 `turn/stream` 的请求地址、请求体、认证说明、cURL 示例和 SSE 事件说明。
- 增加独立的 `/chat/:agentId` 前端页面，不使用管理工作台的侧边栏和顶部管理布局。
- H5 页面使用当前登录态 Bearer Token 调用已发布 Agent 的 `POST /api/v1/agents/{agent_id}/turn/stream` 接口。
- 复用现有 SSE 解析、流式状态管理和 Markdown 消息渲染能力，支持发送消息、流式回复、停止当前请求和错误反馈。
- 仅允许已登录且有权访问的用户调用；Agent 必须已启用并存在已发布版本，后端既有校验继续生效。
- 将会话限定为页面生命周期内的临时会话；不新增会话、消息或运行记录持久化，也不承诺刷新后恢复历史。
- 为调用入口、调用方式弹窗、H5 路由和正式流式对话补充前端测试。

## Capabilities

### New Capabilities

- `published-agent-invoke-h5`: 已登录用户从 Agent 管理界面选择调用方式，并在独立 H5 页面中流式体验已发布 Agent，同时查看 API 调用示例。

### Modified Capabilities

- 无。现有 `agent-turn-api` 的后端接口契约不变，本次仅新增前端正式调用方。

## Impact

- 前端路由：`frontend/apps/web/src/App.tsx`。
- Agent 列表/卡片：`frontend/apps/web/src/features/agents/components/AgentList.tsx` 及相关页面测试。
- 前端 Agent/聊天功能：新增或调整正式 stream service、聊天页面、消息和输入组件，以及测试。
- 复用现有 `debug-parser.ts`、事件类型、流式状态机和 Markdown 渲染；必要时抽取不含 debug 语义的公共逻辑。
- 后端 `turn/stream`、鉴权、发布版本和启用状态语义不变，不新增数据库表、迁移、公开访问凭证或 API Key。
