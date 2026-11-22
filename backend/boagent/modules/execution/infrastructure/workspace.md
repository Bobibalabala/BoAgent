# Workspace backend 设计

Agent workspace 是 execution 的本地持久运行时资源，不是上传 API 或可分享资产。正常 published Session 使用 `AI_DIR/{WORKSPACE_DIR}/{user_id}/{agent_id}/{session_id}/`，默认 `WORKSPACE_DIR=workspaces`；debug turn 使用 `AI_DIR/{WORKSPACE_DEBUG_DIR}/{user_id}/{agent_id}/{session_id}/`，默认 `WORKSPACE_DEBUG_DIR=workspaces_debug`。两个目录名均可通过环境变量配置。部署应将 `AI_DIR` 放在持久卷上；多实例需要共享文件系统，否则相同 Session 在不同实例上的文件不一致。本版本没有清理入口，Session 软删除不删除目录。

路径解析仅接受由服务端验证的 user、Agent 和 Session 标识符；Agent 工具只接触 workspace 内的虚拟路径。后端解析后检查根目录包含关系并拒绝符号链接逃逸。文件接口限于列出、读取、glob/文本搜索、创建或覆盖、编辑。删除、shell 和脚本执行均不开放。

面向对话 UI 的只读文件浏览 API 不调用 Agent 工具，也不向前端暴露宿主路径。列表在请求时递归读取对应 Session workspace，最多返回 1000 个普通文件并跳过符号链接；单文件读取限 25 MiB，校验相对路径、根目录包含关系与符号链接后才读取。Debug HTTP 访问还要求对应 Redis DebugSession 仍有效；正式 HTTP 访问要求 Session 未软删除且 owner 匹配。文件清单和内容不复制到 SQL/Redis，用户上传附件和 `/skills/` 不包含在列表中。

React 使用 LangChain 文件工具适配器；Planning 使用锁定 DeepAgents 版本的 `FilesystemMiddleware` 与本地 Backend，工具 allowlist 不包含 `delete`、`execute`。workspace 组件只构造工具/middleware/backend；LangChain 与 DeepAgents 的 Agent factory 只能由 `core/aicore/agent` 调用。Planning 中默认 `general-purpose` 及受支持的声明式 subagent 必须绑定相同受限 backend 和 allowlist；不能约束的预编译子 Agent 在 workspace enabled 时拒绝。每轮执行创建独立 backend，避免 Session 间共享可变实例。
