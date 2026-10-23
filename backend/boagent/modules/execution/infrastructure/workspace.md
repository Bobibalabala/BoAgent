# Workspace backend 设计

Agent workspace 是 execution 的本地持久运行时资源，不是上传 API 或可分享资产。正常 published Session 使用 `AI_DIR/{WORKSPACE_DIR}/{user_id}/{agent_id}/{session_id}/`，默认 `WORKSPACE_DIR=workspaces`；debug turn 使用 `AI_DIR/{WORKSPACE_DEBUG_DIR}/{user_id}/{agent_id}/{session_id}/`，默认 `WORKSPACE_DEBUG_DIR=workspaces_debug`。两个目录名均可通过环境变量配置。部署应将 `AI_DIR` 放在持久卷上；多实例需要共享文件系统，否则相同 Session 在不同实例上的文件不一致。本版本没有清理入口，Session 软删除不删除目录。

路径解析仅接受由服务端验证的 user、Agent 和 Session 标识符；Agent 工具只接触 workspace 内的虚拟路径。后端解析后检查根目录包含关系并拒绝符号链接逃逸。文件接口限于列出、读取、glob/文本搜索、创建或覆盖、编辑。删除、shell 和脚本执行均不开放。

React 使用 LangChain 文件工具适配器；Planning 使用锁定 DeepAgents 版本的 `FilesystemMiddleware` 与本地 Backend，工具 allowlist 不包含 `delete`、`execute`。workspace 组件只构造工具/middleware/backend；LangChain 与 DeepAgents 的 Agent factory 只能由 `core/aicore/agent` 调用。Planning 中默认 `general-purpose` 及受支持的声明式 subagent 必须绑定相同受限 backend 和 allowlist；不能约束的预编译子 Agent 在 workspace enabled 时拒绝。每轮执行创建独立 backend，避免 Session 间共享可变实例。
