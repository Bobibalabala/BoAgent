## Why

BoAgent 当前模型管理只支持文本对话和图片理解，Agent 只能配置一个聊天模型，无法按需调用具备图片生成能力的模型。引入角色化模型配置和平台内置生图工具后，Agent 可以独立选择聊天模型与生图模型，并将生成结果安全地保存为会话附件，形成可回放、可鉴权的完整生图能力。

## What Changes

- 新增 `image-generation` 能力：支持 OpenAI-compatible Images API 风格的图片生成模型探测、能力确认和运行时调用。
- Agent 模型配置统一为角色化格式，支持独立设置聊天模型和 `image_generation` 模型；本变更不再兼容旧的顶层 `model_id`/扁平 `model_config` 格式，已有旧数据由管理员手动清理。
- 新增平台内置 `image_generation` 工具；仅当 Agent 配置了已确认的生图模型时，在执行期自动装配，不要求管理员手动绑定普通工具记录。
- 生图工具支持供应商返回图片 URL 或 base64，下载/解码后校验图片格式、大小和像素限制。
- 复用私有对象存储，将生成图片保存到 `boagent/images/{asset_id}`，并通过 Turn 的 `assets` JSON 和 `image` answer block 保存可鉴权引用。
- 在 Agent 发布和每次执行前重新校验生图模型启用状态、软删除状态和 `image_generation` 能力确认状态。
- Agent 模型配置未提供 `thinking` 时默认显式关闭 thinking，避免 DeepSeek 等 OpenAI-compatible 模型的供应商默认值穿透；显式开启配置保持有效。
- 补充模型探测、能力确认、Agent 配置、工具装配、thinking 默认行为、图片存储、失败清理、SSE 和前端展示测试。
- **BREAKING** Agent 模型配置只接受 `model_config.models` 角色结构，并新增迁移删除 Agent 表顶层 `model_id` 列；已有旧数据由管理员手动清理，不自动转换。

## Capabilities

### New Capabilities

- `image-generation`: 定义生图模型的能力探测、确认、OpenAI-compatible 调用、结果校验和错误语义。
- `agent-image-generation`: 定义 Agent 的角色化模型配置、内置生图工具自动装配，以及生成图片作为会话附件和 `image` block 返回的完整流程。

### Modified Capabilities

- `agent-runtime-spec`: 扩展运行时模型快照和装配规则，支持聊天模型与生图模型的角色化配置。
- `agent-publishing-versioning`: 发布时校验可选生图模型及其已确认能力，并冻结角色化模型快照。
- `agent-execution`: 执行期按 Agent 快照装配生图工具，并在执行前重新检查模型状态。
- `session-attachments`: 仅保留用户上传附件语义；生图结果使用 Turn `assets` JSON 和独立 S3 图片前缀。
- `infra-storage`: 支持生图临时对象的私有写入、引用确认和失败回收语义。

## Impact

- 后端 `core/aicore/media`、`modules/models`、`modules/agents`、`modules/execution`、`modules/attachments`、`modules/sessions` 的配置、运行时及协议。
- `boagent/builtin_tools` 增加带执行上下文的生图工具实现；模型目录增加生图探测字段和能力结构。
- Agent API、发布快照、执行 SSE、Turn answer JSON 和前端 Agent 编辑器/会话展示发生扩展。
- 复用现有 S3/MinIO、Redis 附件元数据和鉴权图片内容接口；不新增公开图片 URL。
- 首版只承诺 OpenAI-compatible `/images/generations` 风格协议，不实现各厂商私有异步任务协议。
