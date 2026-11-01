## Context

Skill 文件目前作为 S3 对象存储，Skill 数据库记录的 `files` 清单保存相对路径、对象 Key、大小和 content type。服务启动流程位于 `boagent.main.lifespan`，已有异步 S3 读取接口。Agent 的文件能力由 `core/aicore/workspace` 提供：`LocalWorkspace` 绑定一个 Session 根目录，并创建 React 文件工具或 Planning `FilesystemMiddleware`；execution assembler 当前拒绝非空 Skill 配置。Skill 管理 API 支持创建、更新/新增文件、删除文件和删除 Skill。

本设计解决 S3 Skill 文件到本地真实文件的物化，以及将 Agent 当前绑定的 Skill 文件作为只读目录暴露给 Agent。Skill 文件通过现有文件系统工具访问，不增加同类专用工具。Skill 能力独立于可选的 Session workspace：即使 `workspace_enabled` 关闭，Agent 仍可读取绑定 Skill；该开关只控制普通 Session 工作目录的读写能力。`SKILL.md` frontmatter 是 name/description 的权威来源，Skill 管理变更时将解析结果同步到既有 Skill 元数据字段；Agent spec 和 Prompt 使用该派生索引，不在每轮重新读取入口文件。Skill 脚本执行、运行中更新一致性和 Skill 版本固定不在范围内。

## Goals / Non-Goals

**Goals:**
- 服务启动时以数据库文件清单为准，将所有可用 Skill 全量同步到持久化本地根目录。
- Skill 管理变更后更新或移除对应的本地 Skill 目录。
- Agent 通过唯一的一套现有文件系统能力浏览、查找、读取绑定 Skill 的真实本地文件；同一套工具在 workspace 开启时另外访问普通 Session 工作目录。
- Skill 目录只读，且 Agent 不可访问未绑定 Skill 或绕出授权根目录；`workspace_enabled` 不影响 Skill 访问。
- Skill catalog 在 Prompt 中包含 `skill_id`、`name`、`description` 和 `/skills/<skill_id>/SKILL.md` 入口路径；Agent 按需读取全文和引用文件。
- 同步失败不会留下半套目录；启动全量同步失败时应用不进入接流量状态。

**Non-Goals:**
- 执行 Skill 包中的脚本或提供通用 shell。
- 每个 Session 复制一份 Skill 文件。
- 在本变更内制定 Skill 内容版本固定策略。
- 保证 Skill 管理更新与正在运行的 Agent 之间的一致性。
- 新增数据库表或公开 HTTP API。

## Decisions

### 1. 由 Skills 应用层拥有物化能力

新增 Skill materialization application service，接受数据库记录/只读 Skill 文件清单和 S3 client，负责全量同步、单 Skill 同步及删除本地目录。应用启动流程通过 `PublicSkillsCapability` 或明确的模块启动入口调用能力；不得让 aicore、execution 或 main 直接查询 Skill ORM。遵循模块边界：跨模块调用经 `modules.shared`，`core` 不依赖业务模块。

理由：Skill 模块拥有对象 Key、清单和 Skill 生命周期语义；aicore 只需要消费已解析的本地目录路径。

替代方案：把下载逻辑放进 `LocalWorkspace` 或 aicore。拒绝，因为这会让运行时内核依赖 S3/业务清单，并混淆业务同步和 Agent 文件能力。

### 2. 使用独立持久化 Skill 根目录，目录以 skill_id 命名

新增配置项指定本地 Skill root。布局为 `<root>/<skill_id>/<manifest-relative-path>`。目录名采用稳定唯一 ID，而不是可变 Skill 名，避免重名和改名影响物化路径。Agent 可见路径由 workspace 层提供稳定的 `/skills/<skill_id>/...` 命名空间。

部署必须将该 root 配置到可写且容量受控的位置；不能使用每轮创建后会清理的 Session 临时目录。

替代方案：每个 Agent/Session 复制文件。拒绝，因为会造成 N 倍磁盘占用和管理复杂度；用符号链接挂进 Session workspace 也会扩大路径逃逸和写入保护面。

### 3. 每个 Skill 使用 staging 下载后替换

将单个 Skill 的所有 manifest 文件下载到 root 内随机 staging 目录。验证路径、文件数量/总大小、实际文件完整性后，使用同一文件系统内目录替换更新正式目录。失败时删除 staging 并保留既有正式目录。删除 Skill 时只删除 root 下精确匹配且经 resolve 校验的 `<skill_id>` 目录。

启动全量同步以 DB 的有效 Skill 清单为权威来源。每个 Skill 独立 staging/替换；所有 Skill 均成功后，清理 DB 不再存在或不可用的本地 Skill 目录。任一物化失败则 lifespan 抛出启动错误，不开始接受请求。避免在尚未成功完成同步前执行孤儿清理。

### 4. 管理更新后重新物化整个 Skill

创建、单文件新增/更新、单文件删除成功后，重新从当前完整 manifest 下载该 Skill 并替换整个本地目录；删除 Skill 成功后清理目录。全量替换可以正确清除已删除文件，且比逐文件原地更新更容易保证目录完整性。

S3/DB/本地磁盘不共享事务。管理用例不得在物化失败时静默宣称本地同步成功；记录带 Skill ID 的错误并让调用方观察失败。启动全量同步可以从 S3/DB 恢复。运行中的 Agent 更新一致性明确不保证。

### 5. Skill 与 Session workspace 共享一套文件工具但独立授权

扩展 workspace runtime/backend，使一个 Agent workspace 能接收可选的 Session 根目录和绑定 Skill 本地目录映射。Skill 映射始终挂载到 `/skills/<skill_id>/...`，解析为真实本地文件；普通 Session root 只在 `workspace_enabled=true` 时创建。没有 Session root 但有 Skill 时，CompositeBackend 使用拒绝/空的默认 backend，只开放 Skill routes，因此 Agent 仍获得同一套文件工具但不会获得普通文件系统读写权限。

Agent 对 `/skills/<skill_id>/...` 的 read/ls/glob/grep 操作解析为真实本地文件路径。解析必须校验目标 resolve 后仍在对应 Skill root 内；Skill 包导入已拒绝符号链接，物化时也不得创建符号链接。写入接口（write/edit）对 `/skills/` 命名空间无条件拒绝。普通 Session workspace 的读写行为只在 root 存在时可用。React 和 Planning 仍使用同一套文件工具/中间件，不新增 `read_skill_file` 等同类工具。

替代方案：给 Skill 增加专用工具。拒绝，因为会产生重复文件工具并增加 Agent 选择成本；路径命名空间已经足以表达权限边界。替代方案：把 Skill 能力绑定在 workspace_enabled 分支。拒绝，因为 Skill 是 Agent 绑定能力，不应依赖临时工作目录开关。

### 6. Skill metadata 在管理变更时解析，运行时使用派生索引

`SKILL.md` frontmatter 是 name/description 的唯一编辑来源。复用 Skill domain validator 的解析规则，在创建和更新 `SKILL.md` 时提取 metadata，并同步写入现有 `SkillORM.name`、`SkillORM.description` 字段；数据库字段只作为可查询、可生成 spec 的派生索引。Agent 编译/运行不重新打开每个 `SKILL.md`，避免每轮重复 IO；后续如有测量到的性能需求再引入带失效策略的进程缓存，而不是把缓存作为真相。

Agent spec 的 skills 项为对象数组，至少包含 `skill_id`、`name`、`description` 和 `instructions_file`。`instructions_file` 固定为 `/skills/<skill_id>/SKILL.md`，不写入 S3 object key、全文或其它文件清单。

ContextManager 将该数组格式化为精简 system catalog。Agent 发现任务相关 Skill 后，调用现有 `workspace_read_file` 读取入口，再按入口内容中的相对引用渐进式读取 references/assets/scripts 文件；后端不递归注入正文。

### 7. Skill 授权清单来自执行时已选定的 Agent spec

execution 从已选定 spec 中解析 Skill binding metadata，将 skill_id 与本地物化目录映射传给 workspace runtime；该解析不受 `workspace_enabled` 影响。只有普通 Session workspace root 的创建受开关控制。映射只允许绑定项；缺失物化目录、非法 ID 或目录未处于配置 root 内时，装配以稳定错误拒绝，不回退暴露其它目录。执行层不通过 S3 加载 Skill 内容。

Agent system prompt 为每个绑定 Skill 提供 `skill_id`、`name`、`description` 和明确的 `instructions_file`（`/skills/<skill_id>/SKILL.md`）。当任务与 Skill 描述相关时，Agent 使用已有 read_file 工具先读取入口；引用文件按需读取。只注入入口路径和目录元数据，不注入正文或完整路径树。

## Risks / Trade-offs

- [本地持久盘空间不足] → 启动同步检查文件数量/总字节数并报告；运维配置磁盘容量与监控。沿用上传阶段的文件数量/包大小约束，并在物化时再次防御性校验 manifest。
- [多 worker/多进程同时启动或更新同一目录] → staging 使用随机名称，单 Skill 目录替换操作加进程内锁；若部署存在多进程共享同一 root，需要跨进程锁或保证只由单一启动器执行同步。
- [管理更新期间旧目录短暂不可用] → staging 完成前保留旧目录；目录替换尽量采用同文件系统原子 rename。此设计不承诺正在运行的 Agent 的跨文件一致性。
- [只读保护绕过或路径逃逸] → read 与 write 分别使用命名空间路由；对所有操作做规范化和 resolve containment 校验；拒绝链接及 `..`；写工具对 Skill namespace 在进入底层文件操作前拒绝。
- [S3/数据库状态不一致] → DB manifest 是同步权威；启动全量恢复；更新失败显式告警/失败，不在启动同步失败时清理旧数据。
- [异步应用启动中执行大量同步 IO] → S3 下载使用异步客户端；本地文件写入必要时放入线程池，控制并发数，避免阻塞事件循环及耗尽连接/文件描述符。

## Migration Plan

1. 部署配置本地 Skill root，并确保目录可写、持久且容量足够。
2. 发布包含物化服务和启动全量同步的版本；首次启动从 DB manifest/S3 重建本地目录，成功后再开放服务。
3. 发布管理操作触发单 Skill 重物化和 Agent workspace 只读访问的版本。
4. 回滚时可停止向 Agent 暴露 Skill namespace；本地物化目录可保留，后续版本可从 S3 重建。回滚应用代码不需要数据库迁移。

## Open Questions

- 多 worker 部署是否共享同一个本地 Skill root？若共享，需要确定跨进程同步锁/单一同步者策略；若各自使用独立容器盘，则每个 worker 启动分别全量同步。
- 本地根目录配置项的确切名称和默认路径由实现阶段依现有配置风格确定。
- 启动时对 Skill status 的纳入规则需与现有 `SkillStatus` 对齐；至少排除 deleting/invalid 状态，具体可用状态在实现时验证。
