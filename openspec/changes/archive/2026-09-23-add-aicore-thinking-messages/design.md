## Context

当前 `aicore.model` 使用不可变 `ModelConfig`、共用 `(provider, model_kind)` ModelRegistry，并直接返回 LangChain 模型实例。模型可以启用 provider 的 thinking/reasoning，但不同 LangChain 集成或 OpenAI-compatible 服务对参数名和消息结构的处理并不一致；当前配置没有统一表达 thinking，业务层也没有平台自己的 AI 消息类型。

## Goals / Non-Goals

**Goals:**

- 在 `ModelConfig` 中增加可选 `ThinkingConfig(enabled, effort)`。
- 将 OpenAI thinking effort 映射为 `reasoning_effort`，不改变 OpenAI-compatible 的 provider-specific options 机制。
- 定义平台自己的消息类型，至少覆盖文本、reasoning、tool calls、usage、finish reason 和流式增量。
- 将常见 LangChain `AIMessage`/`AIMessageChunk` 内容、additional_kwargs 和 response metadata 规范化为平台消息对象。
- 提供从平台消息回到 LangChain 消息的基础转换，供后续 Agent/Memory 使用。
- 让业务层只依赖 `boagent.core.aicore.model.message`，不直接导入 LangChain message 类。

**Non-Goals:**

- 不实现 execution 的 invoke/stream 编排、WebSocket 协议或持久化事件。
- 不决定一次调用是否向用户输出 reasoning；输出策略由后续 execution 负责。
- 不承诺暴露模型的原始隐藏思维链；只规范化 provider 返回的可用 reasoning 内容。
- 不自动探测每个模型的 thinking 能力，不新增数据库字段或 API。

## Decisions

### 1. ThinkingConfig 放在 config.py

`ThinkingConfig` 与 `ModelConfig` 同属模型实例化配置，包含 `enabled` 和可选 `effort`。thinking 输出方式不放入模型实例配置，因为同一模型实例在生产对话、调试和后台任务中的展示策略可能不同；`none`、`summary`、`stream`、`metadata` 由后续执行层定义。

关闭 thinking 或未提供配置时，Builder 不传 provider 的 reasoning 参数。OpenAI Builder 在启用且指定 effort 时传递 `reasoning_effort`；OpenAI-compatible Builder 根据统一的 `ThinkingConfig` 在内部生成该服务所需的 `extra_body.thinking` 参数。调用方不需要知道 provider 的具体字段，`options` 不得重复承载由 Builder 管理的 thinking 配置。

**替代方案：** 将 output 放进 ThinkingConfig。放弃，因为输出是一次调用策略，不是模型对象的固定构造属性；让调用方通过 `options.extra_body` 手动配置 OpenAI-compatible thinking 也放弃，因为这会使统一配置和 provider 原始协议产生重复来源与冲突。

### 2. 定义 AICore 统一消息模块

`aicore/message/` 是跨 Model、Agent、Tool、Memory、History 和 execution 使用的基础运行时协议，不属于 `aicore/model/`。其中 `types.py` 定义不可变、框架无关的消息结构：`Message`、`HumanMessage`、`SystemMessage`、`AIMessage`、`ToolMessage`、`AIMessageChunk`，以及 `ToolCall`、`ToolCallDelta`、`Usage` 等值对象。AI 消息的 reasoning 与 content 独立存储，流式增量分别使用 `reasoning_delta` 和 `content_delta`。

`aicore/message/langchain.py` 集中负责 LangChain 类型与平台消息类型的转换：

```text
LangChain AIMessage / AIMessageChunk
        ↓
aicore.message.langchain.from_langchain_*
        ↓
aicore.message.types.Message 类型
```

平台消息回传 LangChain 时也使用该转换模块。这样业务层不需要访问 `additional_kwargs['reasoning_content']` 等 provider 差异，也不需要依赖 Model 才能使用消息协议。

**替代方案：** 将消息放在 `aicore/model/message.py`，或仅从该文件重新导出 LangChain 类型。放弃前者，因为消息会被多个 AICore 能力使用；放弃后者，因为业务层仍绑定 LangChain，且无法稳定统一不同 provider 的 reasoning 字段。

### 3. Reasoning 规范化

转换层按明确的候选来源提取 reasoning：LangChain content block 中的 `reasoning`/`thinking`/`reasoning_content`，消息的 `additional_kwargs`，以及可识别的 response metadata。未知结构不强行猜测，不把 reasoning 拼接到普通 content；没有 reasoning 时返回空值，不伪造状态文本。

文本、reasoning、工具调用和 usage 必须分别保留。对于未知 provider 的附加字段，放入脱敏 metadata，不把完整凭据或内部对象 repr 写入消息。

### 4. 流式消息是增量，不是事件编排

`AIMessageChunk` 表达一次 LangChain stream chunk 的规范化结果。它可以携带文本增量、reasoning 增量、tool call 增量和 usage，但不负责决定发送给哪个客户端、如何聚合、是否持久化。execution 后续可据此实现 `ReasoningDelta`/`TextDelta` 事件和 output 策略。

## Risks / Trade-offs

- **[Provider reasoning 字段不统一]** → 集中在 message 转换层处理已知结构；未知结构保守忽略，不伪造 reasoning。
- **[LangChain 消息类型升级]** → 将 LangChain import 和字段访问限制在 `message/langchain.py` 转换边界，并用构造 mock/fixture 测试。
- **[平台消息模型过早固化]** → 只定义当前 Agent/Memory 所需的最小字段，附加信息进入 metadata，避免复制完整 LangChain 类型体系。
- **[敏感内容进入 metadata]** → metadata 只保存可安全使用的结构化值，转换层不复制 credential、Authorization 或异常 repr。
- **[thinking 参数被不支持的 provider 拒绝]** → OpenAI 只在 enabled 且有 effort 时映射；OpenAI-compatible 要求调用方通过 provider-specific options 明确传递。

## Migration Plan

1. 扩展 `model/config.py` 并保持未设置 thinking 时的旧行为不变。
2. 增加 `aicore/message/types.py` 和 `aicore/message/langchain.py`，提供统一消息类型和 LangChain 双向转换。
3. 更新 Model Builder，并从 `aicore/message/__init__.py` 导出消息 API；`model/__init__.py` 只导出 Model 能力。
4. 增加配置、参数映射、消息内容块、additional kwargs、流式 reasoning 和回传转换测试。
5. 运行导入检查和非集成测试；不需要数据库迁移。

## Open Questions

- 各 provider 的真实 reasoning 返回结构需要随着集成测试样本继续补充；本变更只覆盖可稳定识别的通用结构。
- execution 的 `ThinkingOutput`、平台事件命名和 WebSocket 映射另行设计，不在本变更内决定。
