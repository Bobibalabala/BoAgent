## MODIFIED Requirements

### Requirement: 创建 LangChain 模型实例

系统 SHALL 暴露统一的 `aicore.models.create(config)` 入口，并 SHALL 直接返回 LangChain 的 `BaseChatModel` 或 `Embeddings` 实例。`ModelConfig` MAY include an optional `ThinkingConfig`; when present, the selected Builder SHALL map only the provider-supported thinking construction parameters.

#### Scenario: 创建聊天模型

- **WHEN** 使用已注册的 `model_kind=chat` 配置调用 create
- **THEN** 系统 SHALL 调用对应 Builder 并返回 LangChain `BaseChatModel` 实例

#### Scenario: 创建嵌入模型

- **WHEN** 使用已注册的 `model_kind=embedding` 配置调用 create
- **THEN** 系统 SHALL 调用对应 Builder 并返回 LangChain `Embeddings` 实例

#### Scenario: 创建带 thinking 的 OpenAI 聊天模型

- **WHEN** 使用 OpenAI chat 配置并启用 `ThinkingConfig`，且指定 effort
- **THEN** 系统 SHALL 将 effort 映射为 `reasoning_effort`，并 SHALL 继续直接返回 LangChain `BaseChatModel`

#### Scenario: Builder 初始化失败

- **WHEN** LangChain 构造函数因为配置或依赖问题初始化失败
- **THEN** 系统 SHALL 转换为不泄漏完整凭据的 aicore 模型初始化错误
