## Why

当前 Agent 执行没有持久化文件工作区，Agent 无法在同一会话的多轮对话中持续创建和读取文件。为 Agent 提供按用户、Agent 和 Session 隔离的本地工作目录，使文件读写成为可控的运行时能力。

## What Changes

- 为 Agent 增加可配置的 workspace 能力，新建 Agent 默认启用，编辑配置可关闭；发布版本固定该能力配置。
- 为每个 Session 在 `AI_DIR/{WORKSPACE_DIR}/{user_id}/{agent_id}/{session_id}/` 建立持久 workspace，并跨 turn 复用；debug turn 使用独立的 `AI_DIR/{WORKSPACE_DEBUG_DIR}/{user_id}/{agent_id}/{session_id}/`。
- `WORKSPACE_DIR` 默认 `workspaces`，`WORKSPACE_DEBUG_DIR` 默认 `workspaces_debug`，均可通过环境变量配置。
- 向启用 workspace 的 Agent 提供列出、读取、搜索、创建、覆盖和编辑文件的能力；拒绝删除操作。
- 由 AICore Agent Creator 统一创建 React 与 Planning Agent；workspace 层只提供受限工具和 middleware/backend capability，不承担 Agent 创建职责。
- 不提供文件上传/下载 API，不支持命令或脚本执行；不在本变更中实现 workspace 自动清理。

## Capabilities

### New Capabilities
- `agent-session-workspace`: Agent 会话级持久文件工作区及其配置、隔离和文件操作权限。

### Modified Capabilities

## Impact

- 后端：`modules/agents` 的编辑配置与发布快照；`modules/sessions` / `modules/execution` 的 Session 生命周期和每轮执行装配；`core/aicore` 的 Agent Creator 适配。
- 配置：复用 `AI_DIR`，工作区位于 `AI_DIR/workspaces/`。
- Agent runtime：React 与 Planning 使用各自框架适配，遵循一致的文件操作和权限语义。
- 文档与测试：新增能力 spec、模块 API/表设计（如涉及）及运行时适配测试；不新增外部依赖。
