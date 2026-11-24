## Context

BoAgent 当前模型目录的 `model_kind` 只有 `chat` 和 `embedding`，探测只覆盖文本响应与图片输入。Agent 编辑态只有一个 `model_id`，发布快照和运行时 spec 也只 materialize 一个聊天模型。执行层通过 AICore 创建 LangChain `BaseChatModel`，普通 builtin tool 不持有当前 Session、Turn、存储和模型凭据上下文。

仓库已有私有 S3/MinIO 存储、Redis pending 附件元数据、Turn JSON `attachments` 快照、鉴权图片内容接口和 SSE `answer.blocks` 协议。生图能力应复用这些边界，而不是将供应商 URL/base64 写入 Turn 或暴露给前端。

## Goals / Non-Goals

**Goals:**

- 在模型目录中登记、探测和确认 OpenAI-compatible 图片生成模型。
- 将 Agent 模型配置扩展为角色化配置，至少支持 `chat` 和 `image_generation` 两个独立模型角色，并兼容旧单模型输入。
- 在执行期根据发布快照自动创建带当前执行上下文的 `image_generation` 工具。
- 支持 `/images/generations` 风格的 URL 和 base64 图片结果。
- 将结果验证后写入当前 Session 的私有附件存储，返回安全 `image` block，并支持 SSE 和历史回放。
- 在发布和执行前检查模型启用、软删除及确认能力。

**Non-Goals:**

- 不实现厂商私有异步任务、回调、流式生图或视频生成。
- 不把生图模型伪装成 LangChain `ChatModel` 或纳入聊天模型 Builder。
- 不开放永久公开图片 URL，不将 base64 图片持久化到数据库、Redis 会话 JSON 或 SSE。
- 不新增应用级对象清理 worker；遵守现有 S3 对象由独立存储策略管理的契约。
- 不支持用户在对话中直接切换任意模型 ID；模型角色来自已发布 Agent 快照。

## Decisions

### 1. 独立模型角色与兼容转换

Agent 编辑态只接受 `model_config.models.chat` 和可选 `model_config.models.image_generation` 角色，每个角色包含模型目录 ID 与角色专属配置。发布 snapshot 保存规范化后的角色配置和配置值，不保存凭据。旧顶层 `model_id` 和扁平模型参数不再兼容；数据库遗留列由管理员在部署后手动清理。

相比同一模型记录声明所有能力，独立角色能表达生图 endpoint 与聊天 endpoint 不同、能力生命周期不同的事实，也避免执行时将生图模型错误交给 ChatModel Builder。

### 2. image_generation 作为隐式平台工具

`image_generation` 是平台内置工具，但不要求用户在普通工具目录中选择。发布快照存在生图模型角色时，发布校验生图能力；执行装配时创建带 `session_id`、`agent_id`、`turn_id`、凭据、存储和附件写入端口的工具并注入 Agent。没有该角色时不注入工具。

相比复用无上下文 builtin registry，执行期工厂可以隔离凭据和会话范围，同时保持工具目录不承载运行时对象。

### 3. AICore 多媒体适配层

AICore 建立 `core/aicore/media/` 作为媒体技术适配层。首版只实现 `image_generation.py` 和 OpenAI-compatible Images API；同时提供通用媒体结果类型 `types.py`、按能力拆分的 `protocol.py` 及 `media.md` 边界文档。未来增加音频生成、视频生成或图片编辑时，新增独立 provider 协议和 adapter，不创建大一统 MultimediaProvider。

`core/aicore/media` 只负责 provider 请求、响应解析和媒体结果归一化，不负责 asset_id、S3 业务路径、Turn `assets`、权限、SSE 或前端展示。执行层的 `ScopedImageGenerationTool` 调用 media adapter，再交给 `GeneratedAssetService` 保存。

相比把所有媒体能力预先堆在一个接口中，按能力拆分可以隔离图片同步生成、视频异步任务、图片编辑输入等不同生命周期和参数模型。

### 4. 能力探测与确认

模型管理增加 `image_generation` 探测项。探测使用最小无敏感提示词和低成本尺寸；URL 返回需由服务端下载并验证图片，base64 需解码并验证图片。明确 endpoint 不支持记录 `unsupported`，网络/超时/格式异常记录 `error`，只有 `supported=true` 才允许确认。确认逻辑统一调用已有能力依据校验，不能通过手工请求绕过探测结果。

### 5. 图片资产与 Turn 引用

生成图片不复用用户上传附件路径，也不使用 `session_id` 组成对象路径。图片二进制统一保存到私有对象存储 `boagent/images/{asset_id}.{extension}`。Turn 增加 `assets` JSON 字段，保存本轮 Agent 生成资产的内部元数据，包括 `asset_id`、类型、来源、文件名、MIME 类型、大小和内部 `object_key`。AI `answer.blocks` 只保存 `{type: "image", asset_id, filename, mime_type}`，不暴露 `object_key`、供应商 URL 或 base64。`session_id`/`turn_id` 可作为来源关联信息，但不参与对象 key；不新增资产表。

图片内容接口根据 `asset_id` 定位包含该资产的 Turn，再校验认证用户对 Session 的访问权限及 Agent 归属，最后读取私有 S3 对象。S3 前缀不是权限边界，前端不能直接访问 bucket 或 object key。

相比复用 Session 附件，Turn `assets` 能将用户上传输入和模型生成产物分开，同时不引入独立资产表；代价是资产查询、跨 Turn 复用和独立生命周期管理不在首版范围内。

### 6. 事件和失败语义

工具完成后，执行层把生成资产追加到当前 Turn 的 `assets`，并生成安全 image block；SSE 可以在资产元数据已写入当前 Turn 状态后发送 image block。生成失败、取消或 Turn 未正式完成时，不把资产引用写入 answer。S3 已上传但 Turn 持久化失败的对象标记为未引用，遵守现有 operator-managed storage policy，不新增应用级清理 worker。

### 7. 发布与执行双重校验

发布校验聊天模型仍满足现有 chat 能力；若配置生图角色，则校验模型存在、未删除、已启用且确认 `image_generation`。执行装配再次依据发布快照和当前模型目录状态检查，避免发布后模型被禁用仍可调用。运行时 spec 顶层保持兼容结构，但 `model` 扩展为角色映射或增加 `models` 字段时必须由同一版本的 assembler 读取，旧 spec 继续按聊天模型处理。

### 8. Agent thinking 缺省策略

Agent runtime spec 的模型配置可以省略 `thinking`，但 execution 装配时必须将省略解释为 `ThinkingConfig(enabled=False)`，再交给对应 Model Builder 映射为供应商参数。这样 DeepSeek 等默认开启 thinking 的 OpenAI-compatible 模型不会改变 Agent 的默认行为；用户显式配置 `thinking.enabled=true` 时保留 enabled 状态和 `effort`。

该默认值放在 `AgentAssembler` 而不是 AICore Builder 中，因为它只属于 Agent 执行语义。直接调用 AICore 且省略 `ModelConfig.thinking` 的调用方仍保留原有供应商默认语义，避免扩大行为变更范围。历史 draft/published spec 不需要数据迁移，装配器统一在读取时补齐。


- **[供应商协议差异]** OpenAI-compatible 服务对字段和返回值实现不完全一致 → 首版限制为 URL/base64 同步返回，adapter 对响应严格校验，并保留 provider-specific options 扩展点。
- **[图片下载 SSRF]** 生图服务可能返回任意 URL → 只允许从生图请求对应的可信 endpoint 下载，复用出站 HTTP 限制、超时、大小限制和公网地址校验，不接受用户提供的下载 URL。
- **[大对象内存占用]** base64 或远程图片可能很大 → 限制 decoded bytes、Content-Length/流式读取上限和像素数，超限时拒绝。
- **[Turn 与对象存储一致性]** S3 上传和 SQL/Redis Turn 终态不是单事务 → 使用 staged 元数据与正式 Turn 引用，失败对象遵循现有独立存储清理策略，不宣称跨系统原子性。
- **[配置迁移]** Agent 旧字段和新角色字段并存会增加 materializer 分支 → 统一在应用服务边界规范化，发布快照只保存一个规范结构，并添加旧/新格式回归测试。
- **[能力误确认]** 生图接口偶发成功或管理员绕过探测 → 确认接口复用探测依据校验，错误状态不可确认，发布和执行再检查当前状态。
- **[执行复杂度]** 生图工具需要业务上下文，不能成为无状态全局 singleton → 通过 execution factory 注入 scoped context，AICore 只承载技术 adapter 和工具协议。

## Migration Plan

1. 先扩展模型能力 JSON、探测结果 schema、Agent 规范化配置和发布快照格式，保留旧 `model_id`/`model_config` 读取。
2. 部署模型管理与发布校验代码；已有模型按旧 chat 语义继续运行，已有 Agent 发布快照无需迁移即可执行。
3. 部署 OpenAI-compatible adapter、scoped `image_generation` 工具、附件结果写入和 SSE/UI 展示。
4. 管理员创建并探测生图模型，确认能力后在 Agent 编辑器选择生图角色并重新发布。
5. 验证旧 Agent、聊天模型和附件历史回放后，再考虑隐藏旧编辑字段；本变更不删除旧数据库字段。
6. 回滚时停止新的生图工具装配，保留已有图片对象和旧 Agent 快照；旧代码忽略新角色配置，模型管理新增 JSON 字段按未知能力处理。

## Open Questions

- 首版生图参数是否只暴露 `prompt`、`size`、`quality`，还是同时暴露 `style` 和 `n`；设计默认只承诺前三者与固定 `n=1`。
- 生成图片是否允许作为下一轮模型输入；附件链路具备能力，但是否在本次启用由 Agent 配置和能力校验决定。
- 是否需要为生成图片增加来源元数据字段；首版可在内部附件 metadata 标记 `source=image_generation`，不改变公开响应结构。
