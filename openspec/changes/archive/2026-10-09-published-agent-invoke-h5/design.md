## Context

当前 `frontend/apps/web` 是单一 React/Vite SPA。Agent 编辑器中的 `DebugPanel` 已通过 `turn/debug` 消费 draft Agent 的 SSE 流，但 Agent 列表没有正式调用入口，前端也没有消费已发布 Agent 的 `turn/stream` 页面。后端已提供 `POST /api/v1/agents/{agent_id}/turn/stream`，沿用 JWT Bearer 鉴权并校验 Agent 已启用且存在发布版本。

本变更只服务方案 A：已登录用户在当前工作台权限范围内调用自己的已发布 Agent。新页面仍属于现有 SPA，通过独立路由呈现，不新增后端执行协议、数据库表或公开访问机制。

## Goals / Non-Goals

**Goals:**

- 从 Agent 卡片和列表提供清晰的“调用”入口。
- 通过调用方式弹窗区分 H5 对话和 API 调用说明。
- H5 入口在用户点击事件中打开新的浏览器页签，页面不带管理侧边栏和顶部管理导航。
- 在 H5 页面内使用已发布版本的 `turn/stream` 接口完成流式对话。
- 复用已有 SSE 信封解析、消息增量状态和 Markdown 渲染能力，并保留取消、错误和加载状态。
- 让 API 调用说明提供可复制的 cURL 模板，但不把真实 JWT 固化到页面或 URL 中。
- 通过组件、页面、服务和路由测试覆盖主要成功及失败路径。

**Non-Goals:**

- 匿名或公开分享访问、公开 Agent 元数据、嵌入式 Widget。
- 新增 Agent API Key、分享令牌、BYOK 或第三方鉴权机制。
- 会话、消息、运行记录持久化，刷新后的历史恢复和会话列表。
- 修改现有 `turn/stream` 后端协议、发布流程、Agent 权限规则或数据库结构。
- 扩展 tools、MCP、skills 的运行时支持。
- 重构整个前端布局或抽取所有 Debug 命名的既有组件。

## Decisions

### 1. 使用独立前端页面路由，不把 SSE 接口当页面

新增 `/chat/:agentId` 页面路由，并仅包裹现有 `ProtectedRoute`，不包裹 `AppLayout`。浏览器新页签首先通过 GET 加载页面，再由页面内的消息提交动作 POST 到现有 `/turn/stream`。接口本身只返回 SSE 数据，不能承担页面布局、输入交互和错误展示职责。

备选方案是直接把对话嵌入 Agent 编辑器或复用管理布局；该方案会混淆 draft 调试与 published 使用场景，也不符合移动端沉浸式 H5 体验，因此不采用。

### 2. 调用入口使用状态驱动的 Radix Dialog

在 `AgentList` 中增加调用按钮，打开一个调用方式 Dialog。Dialog 内提供 H5 对话和 API 调用两个选项。H5 按钮在同步点击处理函数内调用 `window.open('/chat/<agentId>', '_blank', 'noopener,noreferrer')`，避免浏览器弹窗拦截；API 选项在 Dialog 内展示模板和复制操作。

不直接点击调用按钮就跳转 H5，因为用户还需要能发现 API 调用方式；不使用嵌套 Dialog，避免移动端焦点和滚动管理复杂化。

### 3. 正式流式客户端与 Debug 客户端共享协议基础

将现有 `createSseParser`、事件 envelope 类型和可复用的 reducer/会话逻辑保留为共享基础。新增正式 stream service 或为服务增加明确的 mode/endpoint 参数，发送 `version: 'published'` 并请求 `/turn/stream`。正式聊天页面使用面向用户的消息组件；DebugPanel 继续使用 `/turn/debug`，避免把两种产品语义直接混为一体。

不复制一套 SSE 解析器，因为两个后端端点的信封格式一致；也不把 debug URL 全局替换为 stream，因为编辑器调试必须继续执行 draft。

### 4. 会话只保留在页面生命周期内

首次发送消息时不传 `session_id`，从 SSE `run.started` 或事件 envelope 获得服务端返回的 `session_id`，后续消息在当前页面内复用它。页面关闭或刷新后状态丢失，重新进入页面即开始新的临时会话。前端不伪造历史、不把会话 ID 写入 URL，也不新增持久化 API。

### 5. API 示例使用占位 Token

API 面板显示 `<ACCESS_TOKEN>` 占位符，并明确说明需要当前登录用户的 Bearer Token。复制操作复制模板而不默认展示或持久化完整 JWT，避免把长期凭据放入截图、URL 或不必要的页面状态中。Agent ID 使用当前 Agent 的真实值，API Host 使用相对 `/api/v1` 路径或当前部署配置可替换的占位 Host。

### 6. 页面访问与错误交给现有鉴权和后端资格校验

`/chat/:agentId` 使用现有 `ProtectedRoute`。后端继续负责 owner/admin 可见性、enabled 和 published_version 检查；页面将 401、403、409 和 SSE `run.failed` 映射为用户可理解的提示。不在前端复制权限判断，也不因为列表状态过期而绕过后端校验。

## Risks / Trade-offs

- [临时会话没有历史恢复] → 在页面中明确“当前会话”语义；持久化会话另开变更，不把 `session_id` 误认为历史存储。
- [新页签可能被浏览器拦截] → 仅在用户点击 H5 选项的同步事件中执行 `window.open`，不放到异步回调中。
- [现有流结束事件的 content 为空] → 前端继续累计 `message.delta` 内容作为最终显示，不依赖 `message.completed.content`。
- [客户端停止不一定停止后端执行] → 将停止按钮定义为断开当前读取并结束 UI 状态；不宣称已实现服务端取消协议。
- [Debug 与正式流共享类型时发生语义混淆] → 保持独立 service 入口和页面组件，公共部分只抽取协议解析与纯状态逻辑。
- [API 模板中的 Token 可能被误用] → 默认只显示占位符，并在 UI 中提示不要分享真实 Token；不将 Token 放入链接。
- [Agent 在页面打开后被禁用或撤销发布] → 发送时依赖后端最新资格校验，显示对应错误，不缓存或绕过发布状态。
- [移动端输入框被软键盘遮挡] → 使用移动优先的固定/粘性底部输入区、可滚动消息区域和至少 44px 触控目标，并覆盖窄屏测试。
