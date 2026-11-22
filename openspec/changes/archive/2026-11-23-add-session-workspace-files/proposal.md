## Why

Agent 已能在按会话隔离的 workspace 中创建和修改文件，但用户无法在对话界面发现或取回这些产物。为 debug 与正式对话提供安全的文件浏览、预览和下载能力，可让 workspace 产物成为可用的对话结果；正式会话文件还需能在会话管理详情中重新访问。

## What Changes

- 在 debug 对话中展示当前 debug session 的 Agent workspace 文件，支持文件预览与下载；debug 文件不要求写入数据库或从会话管理页恢复。
- 在正式对话中展示当前 Session 的 Agent workspace 文件，支持预览与下载，并允许从会话管理页的正式会话详情查看。
- 文件列表只包含 Agent 在 workspace 中创建或修改的文件；用户上传的附件仍属于消息输入，不加入工作区文件列表。
- 增加经身份、Agent 与 Session 所有权校验的 workspace 文件列表和内容访问能力，不暴露宿主路径或存储内部路径。
- 本变更不定义 debug workspace 的清理策略；沿用现有文件生命周期行为。

## Capabilities

### New Capabilities
- `session-workspace-files`: 提供 debug 与正式 Session workspace 文件的安全列举、预览、下载及相应前端入口。

### Modified Capabilities
- `agent-editor-debug-workspace`: debug 对话增加当前会话 Agent workspace 文件查看、预览和下载能力。
- `published-agent-sessions`: 正式对话及会话管理详情增加当前正式 Session workspace 文件查看、预览和下载能力。

## Impact

- 后端 execution workspace 路径解析与文件服务；debug 与 sessions 模块的授权路由/服务。
- 前端 Agent DebugPanel、正式 ChatPage、会话管理详情界面及对应服务和测试。
- `docs/modules/execution/`、`docs/modules/sessions/` API 文档；无需新增数据库表，正式 workspace 继续由现有 Session ID 定位，debug state 仍不进入 SQL。
