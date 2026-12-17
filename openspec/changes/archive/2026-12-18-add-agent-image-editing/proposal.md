## Why

当前 Agent 已能生成图片并将图片资产保存到 Turn，但下一轮上下文只恢复助手文本，未恢复工具调用和工具结果，因此 Agent 无法根据历史中的 `asset_id` 继续选择并编辑会话中的图片。需要补齐一条受控的图片编辑链路，让 Agent 保持较高的判断自由度，同时由服务端保证会话归属和对象安全。

## What Changes

- 新增图片编辑能力，允许 Agent 调用图片编辑工具，根据自然语言要求编辑单张图片。
- 允许 Agent 从当前会话已加载的全部历史图片中自行选择编辑目标，包括任意历史 Turn 的用户附件和 Agent 生成/编辑资产。
- 恢复历史 Turn 中的工具调用、工具参数和工具结果 metadata，使 Agent 能看到 `asset_id` 并自行选择编辑目标。
- 模型管理将生图和图像编辑作为统一图像模型类型管理，并分别探测和确认 `image_generation`、`image_editing` 两项能力。
- Agent 的 `image_generation` 与 `image_editing` 角色分别绑定模型目录中的模型 ID；连接信息只保存在模型管理记录中。
- AICore 提供统一图片生成/编辑协议，并在 `core/aicore/media/image/` 下按 provider 实现适配器；运行时根据模型记录的 provider、model name、API Key 和 base URL 装配对应适配器。
- 编辑结果作为新的 Turn image asset 保存，不覆盖原图，并可继续在下一轮被编辑。
- 服务端对 Agent 传入的 `file_id`/`asset_id` 做 owner、Agent、Session 和历史上下文范围校验；不信任模型直接提供的 object key，但不按 Turn 新旧限制合法历史图片的选择。
- 历史上下文只传工具结果中的图片 metadata，不传生成图片 bytes；编辑工具按受控资产引用读取图片本体。
- 不支持多图合成、mask、在线画布编辑器或跨 Session 图片引用；图片来源不按当前轮或上一轮限定，由 Agent 根据已加载历史自行判断。

## Capabilities

### New Capabilities

- `agent-image-editing`: 定义图片编辑模型调用、编辑目标范围、历史工具消息恢复、资产校验和编辑结果持久化。

### Modified Capabilities

- `image-generation`: 将模型管理的图像 model kind 统一为 `image`，分别探测和确认生图与编辑 operation；provider adapters 按 `core/aicore/media/image/` 的供应商分派机制调用。
- `published-agent-sessions`: 修改已发布会话上下文，使历史工具调用和工具结果 metadata 可被下一轮 Agent 使用，并允许 Agent 选择已加载历史中的图片资产作为编辑输入。
- `debug-attachment-history`: 修改 Debug 会话上下文，使 Debug 与正式会话一致恢复工具调用和图片资产引用。

## Impact

- 后端 `core.aicore.media.image` 的 provider-neutral 协议、OpenAI/OpenAI-compatible/Google adapters 和 provider factory。
- 模型目录统一图像 model kind、独立 operation probes、confirmed capabilities 与 provider 连接信息。
- Agent image role 按 model ID 绑定；runtime 从模型目录记录取 provider、model name、API Key、base URL 并装配对应工具。
- `modules.execution` 的上下文构建、工具装配、按 asset_id 解析和 Turn asset 保存。
- 正式会话与 Debug 会话的历史消息结构和 Agent runtime 输入。
- Agent 模型能力/角色配置与图片编辑能力校验。
- SSE、Session 历史响应和现有图片展示/下载链路将复用新增编辑资产。
- 需要新增后端单元测试、执行链路测试、权限边界测试以及前端相关行为测试。
