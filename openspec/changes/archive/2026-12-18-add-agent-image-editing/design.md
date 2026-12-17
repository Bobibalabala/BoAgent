## Context

项目已有图片生成能力：图片生成工具将结果保存为私有 `boagent/images/` 资产，并在当前 Turn 的 `answer.blocks` 与 `Turn.assets` 中保存安全 metadata；运行时也会通过 SSE 展示工具调用和图片结果。正式 Turn 还会保存 `answer.tool_calls`，Debug Turn 使用相同的 Redis 会话/消息结构。

当前 `ContextManager.build_published()` 和 Debug 上下文组装只恢复历史用户消息及助手文本，没有恢复工具调用、工具结果或生成资产引用。因此下一轮 Agent 看不到上一轮 `image_generation` 返回的 `asset_id`，无法自行选择上一轮生成/编辑的图片作为编辑目标。

本变更跨越 `core.aicore.media`、`execution`、`sessions`、`attachments` 和前端现有展示链路。方案必须保持对象存储私有、遵循正式/Debug 会话隔离，并避免把图片 bytes 放入历史上下文。

## Goals / Non-Goals

**Goals:**

- 提供单图图片编辑工具，并支持 OpenAI-compatible `/images/edits`。
- 让 Agent 在下一轮历史中看到工具调用、工具参数和工具结果 metadata，包括 `asset_id`。
- 允许 Agent 将历史中的 `asset_id` 传给图片编辑工具。
- 允许 Agent 从历史工具结果中的 `asset_id` 自行选择编辑目标，包括任意历史 Turn 的生成/编辑资产。
- 图片编辑作为独立的 `image_editing` Agent 模型角色，与 `image_generation` 并列配置。
- 由服务端根据 `asset_id` 验证 owner、Agent、Session 和资产元数据后读取图片 bytes；工具不预加载或扫描历史图片。
- 编辑结果作为新的 Turn image asset 保存，不覆盖原图，并可在后续历史窗口中继续被选择。
- 正式会话和 Debug 会话使用一致的历史恢复语义。

**Non-Goals:**

- 不把生成图片 bytes 或 base64 放入历史消息。
- 不支持多图合成、参考图、mask、局部涂抹或在线画布。
- 不允许跨 Session、跨 Agent 或跨 owner 引用资产。
- 不新增资产表或工具调用表。
- 不改变现有图片展示、下载和私有对象存储的安全边界。

## Decisions

### 1. 图片模型类型与图片操作能力分离

模型目录使用统一的 `image` model kind 表示图像模型；`image_generation` 和 `image_editing` 是独立 operation capability，不再作为 model kind。每次模型探测分别记录两项能力的 `supported`、`unsupported`、`error` 或 `skipped` 状态。管理员确认只允许确认对应探测明确支持的 operation。

探测结果按 operation 独立合并：成功项可加入 confirmed capabilities；明确不支持项可移除该项；`error` 或 `skipped` 不覆盖此前已确认的其他能力。图片探测失败不会丢失同一次探测中成功的另一项能力。

### 2. 模型管理是 provider 连接信息的唯一来源

模型目录记录 provider、模型名称、加密 API Key 和可选 base URL。Agent 的 `model_config.models.image_generation` 与 `model_config.models.image_editing` 只存被选模型的 ID 和角色级运行参数；发布快照根据模型 ID 从模型目录重新解析 provider 连接信息。运行时和模型探测共享同一 provider factory，避免配置或 endpoint 分叉。

同一图像模型可同时绑定给两个 Agent 角色；绑定前分别校验对应的 `image_generation` 或 `image_editing` confirmed capability。

迁移策略：本次不立即改写数据库存量行。模型管理读取时将旧 `image_generation` 与 `image_editing` model kind 兼容映射为 `image`；新建或更新图像模型统一写 `image`。完成部署并确认存量数据可回填后，再由独立迁移将旧 kind 归一化。

### 3. AICore 图片 provider 放在 media/image

`core/aicore/media/image/` 提供统一图片协议、规范化二进制结果类型和 provider factory。每个 provider adapter 实现生成、编辑和关闭接口：

```text
media/image/
├── protocol.py
├── types.py
├── factory.py
└── providers/
    ├── openai.py
    ├── openai_compatible.py
    ├── google.py
    └── xai.py
```

默认 provider 为官方 `openai`；`openai_compatible` 用于显式配置的兼容服务；`google` 使用官方 `google-genai` SDK；`xai` 使用 xAI 专用图片接口。OpenAI/兼容服务实现各自的 Images API；Google Gemini 使用原生多模态 `generate_content`；xAI 编辑请求只发送其官方要求的 `model`、`prompt`、`image` 字段。各 adapter 独立处理 endpoint、认证、参数映射、响应解析和错误归一化，provider 原始响应不离开 adapter。

图片模型记录的可选 `base_url` 传给所选 adapter：OpenAI provider 留空时使用 SDK 官方地址，Google provider 留空时使用 Google 默认地址；配置自定义/代理地址时，探测和运行时都使用该地址。非官方自定义 endpoint 必须作为模型管理里的模型连接配置维护，不写入 Agent 角色或 tool 参数。

### 4. Runtime 根据模型记录 provider 装配工具

`AgentAssembler` 接收从发布 spec 解出的图片角色配置并调用 AICore media/image factory。生图角色存在且 capability 已确认时装配 `image_generation`；编辑角色存在且 capability 已确认时装配 `image_editing`。两个角色可以绑定同一模型 ID，也可以分别绑定不同 provider/model。

工具只处理业务上下文和 asset ID；provider adapter 只接收已解析图片 bytes、MIME 和 prompt，不访问 Session、数据库或对象归属。工具和 TurnService 负责按当前 Session 范围解析资产、校验权限并保存新资产。

### 5. 通过结构化历史消息恢复工具调用

历史上下文按已完成 Turn 恢复为用户消息、助手工具调用 `AIMessage(tool_calls=...)`、对应 `ToolMessage` 和最终助手文本。工具结果只恢复安全 metadata，包括 `asset_id`、文件名和 MIME，不恢复 provider 原始响应、密钥、URL 或图片 bytes。

Agent 根据历史 tool result 自行选择 `asset_id`。编辑工具收到 ID 后按 owner、Agent、Session/DebugSession 查找 Turn asset metadata，按需读取单张图片；不预加载或扫描所有历史图片。找不到或越权时返回稳定的 `image resource not found`。

### 6. 编辑结果继续使用现有 Turn asset 机制

编辑结果写入私有 `boagent/images/{asset_id}.{extension}`，当前 Turn `assets` 与 answer image block 保存安全 metadata，source 为 `image_editing`，可记录源 asset ID。原图不覆盖，新的 asset 可在后续 history window 内被 Agent 选择。

### 7. 正式与 Debug 使用相同消息恢复语义

正式 SQL Turn 和 Debug Redis Turn 使用相同的历史工具消息转换规则；两者按各自 Session 作用域校验 asset ID，并仅在工具调用时读取所选图片。

## Risks / Trade-offs

- [不同 provider 的图像参数集合不一致] → 统一协议只承载 prompt、源图、MIME、可选尺寸和质量；provider adapter 负责映射，不能识别的通用选项由 adapter 明确拒绝或忽略并写测试。
- [图片探测会产生外部请求或费用] → 模型管理显式发起探测；两项 capability 分别记录结果，部分失败保留另一项明确成功的证据。
- [自定义 base URL 的协议与 provider 不匹配] → provider 类型由管理员显式选择，探测和 runtime 使用同一 factory；错误保留脱敏 provider code/message，帮助区分协议或 endpoint 不兼容。
- [模型传入伪造 asset_id] → 工具按当前 owner、Agent、Session、Turn assets 和对象 namespace 校验，绝不由模型提供 object key。
- [历史工具调用格式损坏] → 非法历史条目安全跳过并保留文本上下文，不阻断整个会话。
- [输入 token 或对象 IO 增加] → 历史只传图片 metadata；只在 Agent 选择 asset ID 后读取目标图片。

## Migration Plan

1. 增加统一 `image` model kind 和 capability 字段映射，同时兼容旧 `image_generation`/`image_editing` model kind 记录并在读时归一化。
2. 新建 AICore `media/image` provider factory 和各厂家 adapter，保留旧 OpenAI-compatible 配置的读取兼容。
3. 模型管理列表/表单展示统一图像模型类型，并分别探测生图和编辑能力；模型表的 API key 与 base URL 继续为唯一凭据来源。
4. Agent 的图片角色按 model ID 绑定，runtime 从模型目录解析 provider 配置并装配对应工具。
5. 旧 Turn 缺少 tool_calls/asset metadata 时沿用文本历史行为，不要求数据迁移。
6. 回滚时可停用图片角色并回滚 runtime；已有图片 asset 继续使用现有读取和下载接口，不删除对象。

## Open Questions

- 旧 `image_generation` 与 `image_editing` model kind 记录是否在本变更增加 Alembic 迁移改成统一 `image`，还是仅通过 schema 层兼容映射并在后续维护窗口迁移？
- 当前支持 OpenAI、Google 和 OpenAI-compatible 三类 adapter；其他 provider 是否延后，先通过统一协议扩展？
