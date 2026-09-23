## Context

`ModelConfig` 目前通过 `options` 映射传递 LangChain 构造参数，并以显式字段表示模型标识、凭据、地址、超时、重试和 thinking 配置。实际依赖版本的 ChatOpenAI、ChatAnthropic 与 ChatOllama 都提供温度、输出长度或 top-p 能力，但 token 上限字段名称并不统一；OpenAI 使用 `max_completion_tokens`，Anthropic 使用 `max_tokens`，Ollama 使用 `num_predict`。Embeddings 模型不具有这些聊天生成参数。

本变更为稳定的通用配置 API 增加三个可选字段，Builder 负责按 Provider 映射。`options` 仍是低层扩展接口，但不得与新字段产生隐式优先级。

## Goals / Non-Goals

**Goals:**

- 将 `temperature`、`max_tokens`、`top_p` 作为 `ModelConfig` 可发现且可校验的可选字段。
- 将显式设置的值传给支持它们的 chat Builder；未设置时不传相应参数，维持 LangChain/Provider 默认值。
- 对 embedding 使用这些 chat-only 参数、与 `options` 重复设置，以及 Provider 无法映射的参数，明确报配置错误而非静默忽略。
- 更新 AICore Model 文档和单元测试，覆盖字段校验、各 Builder 映射和错误情况。

**Non-Goals:**

- 不移除或改变 `options` 对其他 Provider 专属构造参数的扩展用途。
- 不新增模型 Provider、Embedding Builder 或逐次 invoke 调用参数覆盖功能。
- 不保证远端服务端/特定模型接受参数；Builder 映射成功不代表服务能力兼容。
- 不在本变更中增加 temperature/top-p 的 Provider 特定范围校验或按模型名探测能力。

## Decisions

- **字段是可选值，默认 `None`。** 只有调用方显式设置时 Builder 才传值；不在 AICore 中推断 LangChain 或服务端默认值。
- **三个字段限定为 chat。** `ModelConfig` 创建时 `model_kind='embedding'` 且任一字段非 `None`，必须抛出 `ModelConfigError`。这样在初始化边界直接暴露无效配置。
- **Builder 负责 token 上限名称映射。** OpenAI 与 OpenAI-compatible Chat Builder 将公共 `max_tokens` 传给 ChatOpenAI 的 `max_tokens` 字段；当前 langchain-openai 通过该字段别名把请求负载转换成 `max_completion_tokens`。Anthropic 映射至 `max_tokens`；Ollama 映射至 `num_predict`。温度和 top-p 传递为各自集成的 `temperature` 与 `top_p` 参数。当前四个 chat Builder 均支持这三个构造字段。若未来集成不支持某个显式字段，必须报出明确 `ModelConfigError`，不能将字段吞掉。
- **显式字段与 `options` 同名视为冲突。** 只要调用方对显式字段赋非 `None` 值，同时 `options` 包含对应公共键（`temperature`、`max_tokens` 或 `top_p`），即拒绝配置。`max_tokens` 作为公共语义名，即使 OpenAI Builder 底层使用 `max_completion_tokens` 也按 `options['max_tokens']` 检测冲突；具体 Builder 也需避免把未识别的 `max_tokens` 原样传给不接受它的构造器。
- **保留 Provider 专属扩展。** 未由 `ModelConfig` 显式字段拥有的参数继续由 `options` 透传，不扩大为通用字段。

## Risks / Trade-offs

- [服务端/具体模型对参数的支持及组合限制不同] → 仅 Builder 能确认 LangChain 构造参数可接收；服务端校验错误继续经现有工厂错误转换暴露，文档说明适用范围由 Provider 决定。
- [OpenAI token 参数随 LangChain/SDK 版本演进] → 映射以项目依赖的 LangChain OpenAI 版本为准，并用构造器参数测试固定行为；升级依赖时同步复核。
- [公开配置 API 增加 chat-only 校验] → 仅拒绝以前会通过 options 传入但对 Embeddings 无效的用法；错误在配置创建时给出。

## Migration Plan

无需数据迁移或依赖变更。调用方可将 `options` 中的公共参数迁移至同名 `ModelConfig` 字段；同名重复配置会被拒绝。其他 `options` 项保持不变。回滚可移除新增字段及映射，旧式 `options` 用法仍可恢复。

## Open Questions

- 无。