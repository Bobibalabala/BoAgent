## Why

Skill 文件目前只存储在 S3，Agent execution 尚不能通过现有文件系统工具读取绑定的 Skill。每轮运行时直接下载会重复消耗对象存储和网络资源；本变更在服务启动时全量物化 Skill，并在 Skill 管理变更时更新本地副本，使 Agent 能从真实本地文件中发现和读取 Skill。

## What Changes

- 增加持久化本地 Skill 根目录；服务启动时根据数据库 Skill 文件清单从 S3 全量同步有效 Skill，使用 staging 和目录替换避免留下半成品，同步失败时阻止服务接收流量。
- Skill 创建、文件新增/更新/删除及 Skill 删除成功后，更新或清理对应的本地物化目录。
- Agent workspace 将绑定 Skill 的真实文件以只读目录暴露给现有文件系统工具；Skill 能力不受 `workspace_enabled` 影响，Agent 可浏览目录并读取 `SKILL.md` 与包内资源，不能写入 Skill 文件。
- `SKILL.md` frontmatter 的 `name` 和 `description` 作为 Skill 的权威元数据来源，在 Skill 管理变更时同步到现有 Skill 索引字段；Agent 编译时将 `skill_id`、元数据和 `/skills/<skill_id>/SKILL.md` 入口路径注入 Prompt。
- 保持只有一套现有文件工具：`workspace_enabled` 只控制普通 Session workspace 是否可读写，不新增 Skill 专用的同类工具；Agent 按需用现有 `read_file` 渐进式加载 Skill 内容。
- 将启动恢复、Skill 管理变更和 Agent 运行时只读访问纳入测试。

## Capabilities

### New Capabilities
- `skill-materialization`: 从对象存储恢复并维护本地 Skill 文件目录，供运行时受控访问。

### Modified Capabilities
- `skill-management`: Skill 管理操作成功后同步维护对应本地物化目录。
- `agent-execution`: Agent 运行时只能通过文件系统读取当前绑定 Skill 的本地只读文件。

## Impact

- 后端 `modules/skills` 应用服务、存储访问及模块公开能力；FastAPI lifespan 启动流程。
- `core/aicore/workspace` 文件系统能力、Agent 装配和 execution 对绑定 Skill 的授权传递。
- 配置中的本地 Skill 根目录及其部署持久化目录要求。
- 不新增公开 HTTP API 或数据库表；不包含 Skill 脚本执行，不定义 Skill 版本固定策略，不处理运行中 Skill 更新的一致性。
