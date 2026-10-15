## Context

当前 Agent 模块只保存 `skill_ids` 引用，Skill 管理模块尚未实现；运行时 Spec 中的 Skills 仍是占位能力。仓库已有 S3/MinIO 抽象和对象 Key 由业务模块维护的约定。本变更先实现单版本 Skill 资源管理，不引入版本表，也不在本阶段实现运行时 Skill 装配。

## Goals / Non-Goals

**Goals:**

- 建立 `skills` 模块，提供 Skill 元数据和文件清单管理。
- 支持模板创建和 ZIP 导入两种创建方式。
- 校验 Agent Skills 规范，至少验证 Skill 根目录、`SKILL.md`、frontmatter 的 `name` 与 `description` 及安全路径。
- 将每个文件保存到对象存储，并在单表 JSON 文件清单中记录相对路径和 `object_key`。
- 默认使用 `boagent` bucket，但 bucket 不进入数据库；由 `skills/domain` 统一定义。
- 实现公有/私有可见性和基于 Agent 引用的删除、可见性变更保护。

**Non-Goals:**

- 不设计 Skill 版本、版本发布、回滚或历史修订。
- 不保留或管理 Skill 的原始 ZIP 文件；ZIP 只作为导入输入。
- 不实现 Skill 脚本的执行沙箱、扫描服务或运行时注入。
- 不改变 Agent 发布快照和 execution assembler 的完整 Skill 装配行为。

## Decisions

### 单表和文件清单

使用 `skills` 单表，主键字段明确为 `skill_id`。表包含 `owner_id`、`name`、`description`、`is_public`、数值编码的 `status`、JSON `files` 以及时间戳。`files` 中每项至少包含 `path`、`object_key`、`size` 和 `content_type`。当前文件内容直接覆盖，暂不保存历史版本。

选择 JSON 文件清单而不是 `skill_files` 子表，是因为当前只需要按 Skill 加载文件树和对象映射；未来需要单文件搜索、细粒度审计或版本时再拆表。

### 对象存储和写入顺序

`skills/domain/storage_keys.py`（名称可按实现调整）集中定义默认 bucket `boagent`、`skills/{skill_id}/` 前缀及路径安全规则。数据库只保存完整 `object_key`，不保存 bucket，也不依赖读取时重新推导 Key。

创建和导入采用临时对象策略：先在临时目录解压/生成并完成格式校验，再将全部文件上传到 S3，最后在同一数据库事务中写入 Skill 记录。数据库失败时删除已上传对象；单文件更新先写新对象并更新 JSON 清单，删除文件时先确认不能删除必需的 `SKILL.md`。

### 两种创建方式

- 模板创建：后端生成最小合法目录和 `SKILL.md`，允许请求提供初始名称/描述；校验通过后上传。
- ZIP 导入：后端拒绝路径穿越、绝对路径、符号链接、加密压缩包和超出大小/数量限制的归档，解压后识别唯一 Skill 根目录并校验规范，然后逐文件上传。

不直接把客户端 ZIP 解压到最终对象路径，避免校验失败留下可见或难以清理的对象。

### 规范校验

使用 Agent Skills 目录规范：Skill 必须有根目录 `SKILL.md`；frontmatter 必须包含合法的 `name` 和 `description`；名称与目录、文件路径使用规范化安全值；Skill 文件清单中只记录相对路径。校验器作为纯领域/应用算法实现，不依赖 S3 或 ORM。

### 权限和引用保护

`is_public=false` 时只有 owner 可以查看、绑定和管理；`is_public=true` 时其他用户可以查看并将其绑定到自己的 Agent，但编辑、删除和修改可见性仍只有 owner。对象存储不设置匿名公开，文件读取必须经过 API 鉴权。

修改 `true → false` 或删除前，应用服务必须检查任意 Agent 的 `skill_ids` 是否包含该 `skill_id`。存在任意引用时返回冲突并拒绝操作；即使引用者是 owner 自己也不能绕过。Skill 被引用时仍允许 owner 修改普通文件内容，但不能执行上述两项破坏引用的操作。

### 跨模块引用检查

Skill 应用服务通过 `modules.shared` 暴露的 Agent 只读能力查询引用关系，不直接读取 Agent ORM 或仓储。若现有 Agent 端口不足，先扩展只读 Capability；不在 Skills 仓储中做跨表写入或隐式提交。

### 枚举存储

状态等固定枚举使用稳定数字编码（例如 `SMALLINT` + `IntEnum`），编码发布后不可复用或重排。`is_public` 使用布尔字段；名称、描述、对象 Key、MIME 类型等业务数据使用字符串。

## Risks / Trade-offs

- [对象存储与数据库无法共享事务] → 上传全部对象后才写数据库；失败时清理对象，并保留清理失败日志/重试入口。
- [并发编辑导致文件清单覆盖] → 更新时使用最新 Skill 记录，并在后续实现中增加 `updated_at` 或条件更新校验。
- [ZIP 炸弹或恶意路径] → 限制压缩包大小、解压总大小、文件数量、目录深度，拒绝路径穿越、符号链接和加密归档。
- [单表 JSON 文件清单查询能力有限] → 首版以 Skill 级加载为目标；需要单文件检索或审计时再拆分文件表。
- [删除 S3 文件部分失败] → 先标记 `DELETING` 数字状态，清理成功后删除数据库记录，失败时保留记录供重试。
- [公有 Skill 内容被误认为 S3 公共对象] → Bucket 保持私有，所有对象访问通过后端鉴权代理。
- [未做版本导致编辑影响后续使用] → 本阶段明确单版本语义；Agent 发布快照冻结/复制 Skill 内容属于后续发布能力，不在本变更内实现。

## Migration Plan

1. 增加 `skills` 表及迁移，主键列使用 `skill_id`，状态使用数字编码。
2. 部署 Skills 模块 API、对象 Key 领域逻辑和规范校验器。
3. 开发环境使用现有本地 S3/MinIO 配置，默认 bucket 为 `boagent`。
4. 先开放模板创建和 ZIP 导入，再开放文件编辑、删除和可见性变更。
5. 若部署失败，回滚应用版本；若已产生孤立对象，依据 Skill 前缀和创建任务日志清理，不直接删除已有数据库记录。

## Open Questions

- Agent Skills 规范的校验是否在首版只覆盖结构和 frontmatter，还是同时限制允许的扩展名、脚本权限和资源大小，需要实现阶段结合安全策略确认。
- 删除操作是否需要异步清理任务，取决于单个 Skill 文件数量和对象存储延迟；首版可采用同步清理加 `DELETING` 重试状态。
