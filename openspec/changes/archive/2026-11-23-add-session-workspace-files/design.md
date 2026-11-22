## Context

现有 execution workspace 已按 user、Agent、Session 隔离，正式会话和 debug 使用不同根目录，提供受限文件读写工具；但没有给 H5 使用的文件列表/下载 API。附件能力面向用户上传输入，不能代表 Agent workspace 产物。正式 Session 详情以 SQL 为准，Debug session 使用 Redis TTL 且不持久化到 SQL。文件系统目录本身按现有规则保留，不随 session reset/软删除自动清理。

## Goals / Non-Goals

**Goals:**
- 让 debug 对话与正式对话查看当前会话内 Agent 创建或修改的 workspace 文件。
- 提供安全的文件列表、文本/图片预览及下载；正式 Session 详情可在会话管理页访问同一 workspace。
- 保持 debug state 不写入 SQL，用户上传附件不混入 workspace 产物列表。

**Non-Goals:**
- 将文件内容或文件清单复制进数据库，创建文件版本历史或资产表。
- 在会话管理列表直接展示文件；只要求正式会话详情提供入口。
- 清理 debug workspace、debug reset 联动删除或文件配额/版本管理。
- 文件编辑器或 UI 内修改 Agent 文件。

## Decisions

### Workspace 文件仍以现有 Session 目录为权威

列表与读取 API 在请求时访问已解析的 workspace 根目录，不把清单重复存入 SQL/Redis。正式 Session 继续使用 `workspaces/{owner_id}/{agent_id}/{session_id}`；debug 使用 `workspaces_debug/...`。因此正式详情在服务重启后可按正式 session ID 重新定位文件；debug 仅能在 debug session 尚有效且调用者持有该 ID 时查看。目录若不存在，返回空列表而不是创建新 workspace。

备选方案是每次文件写入时写入数据库索引；拒绝该方案，因为这会引入双写一致性、迁移和 debug 持久化问题，而文件系统本身已是 workspace 的权威存储。

### 通过受限 API 提供列表和文件内容

新增 workspace capability/service，复用现有 path resolver 的主体/session 校验与根目录边界策略。列表只返回相对路径、名称、大小、媒体类型及必要的修改时间；不返回绝对路径。读取/下载只接受 workspace 相对路径，规范化并确认解析结果仍位于该 Session 根目录内，拒绝符号链接逃逸、目录读取、越界路径和不存在文件。API 不支持写入、删除、任意路径查询或列出 `/skills/` 只读命名空间。

列表应递归列出 Agent workspace 中的普通文件，不包含用户上传附件（其对象位于独立附件存储）。禁止把内部 `user_id`、绝对目录、S3 key 等内部值返回前端。

### 授权必须在每个请求重新校验

debug 路由先校验 Agent 所有权以及 Redis DebugSession 的 owner、Agent 归属；正式路由先通过现有 Session service 校验 owner、Agent 和未删除状态。前端传入的路径仅为 workspace 内相对文件路径，不能决定 workspace 根目录或身份。无权访问与资源不存在使用不泄露存在性的响应。

### 预览与下载由同一安全读取能力支撑

前端从列表选择文件，按需获取内容。仅 `text/plain`、`text/markdown`、`text/csv` 和 PNG/JPEG/WebP 可预览；HTML、SVG 及其他类型仍可下载。响应使用服务端识别/允许的 Content-Type、`nosniff` 与安全的 Content-Disposition；主动内容不得作为可执行 inline 内容渲染。下载文件名从安全 basename 生成。列表上限为每个 Session workspace 1000 个普通文件；单文件读取上限 25 MiB，前端仅对不超过 1 MiB 的支持类型内联预览，超过该阈值仍可下载。其他内容强制 attachment/octet-stream，设置 `private, no-store`。

### 文件列表刷新策略

对话首次进入及每轮终态后刷新；当前轮运行期间无需逐 token 重载。正式会话详情加载时获取当前 workspace 文件列表。手动刷新入口可用于同一会话外部写入等少见情况。该策略不要求新增 SSE 文件变更事件。

## Risks / Trade-offs

- [本地持久卷在多副本间未共享时，详情请求可能落到无文件副本] → 继续遵守现有 AI_DIR 共享持久卷部署约束，并对目录不存在显示空列表/可重试状态。
- [workspace 工具和 HTTP 文件路由发生路径策略分叉] → 共用 resolver/安全路径验证，并覆盖路径穿越、符号链接与跨主体测试。
- [下载路径或 MIME 被用于内容嗅探/XSS] → 不信任客户端 MIME，限制 inline 预览类型并设置安全响应头。
- [正式 Session 软删除后 workspace 仍保留] → 删除 session 后 API 按现有 Session 授权语义拒绝访问；不改变既有磁盘清理策略。
- [大目录枚举或大文件下载造成资源开销] → 有界列表/分页与流式内容响应的具体阈值由实现结合现有服务约束确定，并确保不对任意路径递归扫描。

## Migration Plan

1. 新增 workspace 文件能力与授权 API，不新增数据库 schema。
2. 接入 debug 对话、正式对话和正式会话详情 UI，并添加 API/服务/组件测试。
3. 同步 execution、sessions 的 API 文档及 workspace 文档。
4. 回滚时移除 API/UI 即可；workspace 文件和现有会话数据不迁移、不删除。

## Open Questions

无。
