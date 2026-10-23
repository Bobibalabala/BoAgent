## Context

当前 Agent ORM 已支持 `skill_ids`、工具和 MCP 绑定；发布快照用于固定运行配置。执行模块在获得 Session/turn 后加载 Agent spec 并装配 runtime。React Agent 使用 LangChain `create_agent`，Planning Agent 使用 DeepAgents `create_deep_agent`。当前没有通用 workspace 生命周期或文件工具配置。

本变更目标是为一个用户的一个 Agent Session 建立持久目录，使同一 Session 后续 turn 读写相同文件，同时不向 Agent 暴露宿主机其它路径。配置根目录复用 `settings.ai_dir`，路径为 `AI_DIR/workspaces/{user_id}/{agent_id}/{session_id}/`。

## Goals / Non-Goals

**Goals:**

- 新建 Agent 默认启用 workspace，编辑态允许关闭；发布快照固定启用状态。
- Session 的 workspace 跨 turn 保留，按 user、Agent、Session 三个维度隔离。
- 为启用 workspace 的 Agent 提供列目录、读取、搜索、创建、覆盖和编辑能力。
- React 和 Planning 使用框架适配器接入同一平台文件操作语义。
- 拒绝删除、shell、脚本执行以及访问 workspace 根目录以外的文件。

**Non-Goals:**

- 用户文件上传/下载 API、workspace 分享或跨 Session 文件访问。
- 脚本/命令执行、网络访问或执行沙箱。
- workspace 自动清理、配额和版本历史。
- 让 Agent 修改自身配置或其它 Session 的 workspace。

## Decisions

### Workspace 生命周期和位置

workspace 以 Session 为生命周期边界，首次需要执行时按 `AI_DIR/workspaces/{user_id}/{agent_id}/{session_id}/` 懒创建，之后每轮复用。Session id 由服务端确认归属后取得；不得使用调用方未经校验的路径片段构造文件系统路径。Session 软删除不自动删除 workspace，本变更不提供清理入口。

选择 `AI_DIR/workspaces` 而非 Agent spec 目录或临时目录，是为了复用项目运行时文件根配置、避免与 spec 混放，并保证进程重启后保留。部署必须将 AI_DIR 指向持久卷；多副本部署需要共享该目录，否则不同副本之间无法保证同一 Session 的文件一致性。

### Debug workspace layout

Debug turn 与 published Session 使用不同的 workspace 根目录，避免草稿调试文件污染已发布 Session：published 使用 `AI_DIR/{WORKSPACE_DIR}/{user_id}/{agent_id}/{session_id}/`，debug 使用 `AI_DIR/{WORKSPACE_DEBUG_DIR}/{user_id}/{agent_id}/{session_id}/`。默认目录名分别为 `workspaces` 和 `workspaces_debug`，由 `WORKSPACE_DIR`、`WORKSPACE_DEBUG_DIR` 环境变量配置；两者均为相对于 `AI_DIR` 的安全目录名。Debug workspace 仍按 `workspace_enabled` 控制，首次 debug turn 懒创建，后续同一 debug session 复用。


平台定义统一的 workspace 文件操作语义，最少包含 `ls`、`read_file`、`glob`、`grep`、`write_file` 和 `edit_file`。模型只能使用虚拟 workspace 路径；所有路径都必须规范化并在解析符号链接后验证仍处于该 Session 根目录内。Agent-facing 工具和 backend 都拒绝删除操作。文件操作不开放任意宿主路径。

### Agent 配置和发布

将 workspace enabled 作为 Agent 运行能力配置，而非普通用户工具记录。新 Agent 默认 enabled；编辑态可关闭。发布快照保存该布尔配置，已发布 Agent 的行为由发布快照决定。旧数据缺少该字段时按 enabled 处理，以便已有 Agent 获得所述默认能力；如迁移风险评估要求保守启用，可在实现前调整此兼容策略。

### 框架适配

执行层负责取得已授权的 user_id、agent_id、session_id 并创建本轮 workspace 描述；AICore Creator 负责注入框架能力。React 通过 LangChain tools 接入统一文件操作；Planning 通过 DeepAgents filesystem middleware/backend 接入。两者共享路径策略和操作权限，不在 execution 业务流程散布 Agent 类型判断。Planning 不能因使用 filesystem middleware 而自动获得 execute 工具。

### Agent 创建职责唯一归属

`boagent.core.aicore.agent.factory` 是 BoAgent 调用 LangChain `create_agent()` 或 DeepAgents `create_deep_agent()` 的唯一位置。`core/aicore/workspace` 只负责生成绑定当前 Session backend 的 workspace tools、middleware 或 backend，不创建、不包装 Agent runtime；`execution` 只构造并传递本轮 workspace capability，不按 Agent 类型直接创建框架 Agent。

启用 workspace 的 React Creator 将 workspace tools 合入原工具集合后调用 LangChain factory。启用 workspace 的 Planning Creator 在调用 DeepAgents factory 前准备受限 filesystem middleware/backend，并让默认 FilesystemMiddleware slot 使用该组件。锁定的 DeepAgents 版本按 middleware `.name` 合并，匹配时覆盖默认实例；这一依赖须由版本回归测试保护。只传 `backend=` 不代表工具 allowlist：权限仍需限定为 `ls`、`read_file`、`write_file`、`edit_file`、`glob`、`grep`。

Planning 主 Agent 和默认 `general-purpose` 子 Agent 都必须使用同一 Session backend 和文件工具 allowlist。声明式子 Agent 只有在 Creator 能确保其 filesystem middleware 被替换为受限实例时才受支持；对无法约束的预编译子 Agent，workspace 开启时必须 fail closed，不能假定主 Agent 的 middleware 会限制独立子图。最终工具集中不得包含 `delete`、`execute` 或 shell/script 执行能力。每个执行实例拥有自己的 workspace/backend，不跨 unrelated Session 共享可变 backend。

### 生命周期和并发

文件系统访问只在该 Session 的 Agent turn 中发生。Session 已有同 Session 同时运行 turn 的冲突检查，应作为串行执行的基础；文件写入仍需采用安全的路径解析和原子写入，避免部分写入产生损坏。workspace 不应跨用户、Agent 或 Session 复用可变 backend 实例。

## Risks / Trade-offs

- [AI_DIR 位于临时容器层时重启丢失文件] → 部署要求将 AI_DIR 挂载持久卷，并在配置文档中明确。
- [多个服务副本使用各自本地盘导致 Session 文件不一致] → 第一版部署约束为单实例或共享持久卷；后续可演进到远程 workspace backend。
- [符号链接、路径穿越导致逃逸] → 拒绝上传/创建符号链接，规范化路径并验证解析后的路径位于 workspace 根目录内；避免跟随 workspace 内不可信链接。
- [文件内容过大占用模型上下文或内存] → 文件读取支持分页/大小限制，工具结果有界；具体限值由实现按现有框架能力确定并测试。
- [DeepAgents 文件工具版本变化] → 依赖锁定版本并测试其 BackendProtocol、FilesystemMiddleware 工具 allowlist 与 Planning Agent 行为。
- [旧 Agent 启用默认值影响范围较大] → 保持字段缺失时 enabled 的兼容策略明确可测试；如产品希望仅新建 Agent 开启，需调整 proposal/spec。

## Migration Plan

1. 增加 Agent workspace 配置默认值及发布快照字段；兼容旧 Agent 和旧发布快照。
2. 增加受限本地 workspace 文件访问实现与 React/Planning 适配。
3. 在执行 turn 装配中按验证后的 user/agent/session 标识解析并创建 workspace。
4. 运行单元和集成测试，验证跨 turn 持久、跨主体隔离、拒绝删除/执行、路径逃逸拒绝。
5. 部署时确认 `AI_DIR` 使用持久卷。回滚可关闭 workspace 能力；已写入文件保留在 `AI_DIR/workspaces`，不影响 Agent spec 和数据库数据。

## Open Questions

- 文件大小、单次读取行数、grep 扫描上限和 workspace 总容量的初始限制值，应在实现时按现有工具边界和部署资源确定。
- 旧 Agent 及旧发布快照缺省时启用 workspace 是本提案基于“新建 Agent 默认启用”作出的兼容推断；若只希望新建 Agent 默认启用，应在实现前改为旧数据缺省关闭。
