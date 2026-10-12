# aicore-model Specification

## Purpose
TBD

## Requirements

### Requirement: 运行时模型配置

系统 SHALL 提供不依赖业务 ORM 的运行时 `ModelConfig`，用于描述一次模型实例化所需的 provider、模型类型、模型名称、凭据、地址、参数和超时策略。`ModelConfig` SHALL 提供可选的聊天生成默认参数 `temperature`、`max_tokens` 和 `top_p`；未配置（`None`）时 SHALL 保留集成默认值。上述参数 SHALL 仅适用于 chat 模型，不得同时通过显式字段和 `options` 重复配置。`temperature` SHALL 为非负数，`max_tokens` SHALL 为正整数，`top_p` SHALL 位于 0 到 1 之间（含边界）。

#### Scenario: 创建聊天模型配置

- **WHEN** 调用方提供 `provider`、`model_kind=chat` 和 `model_name`
- **THEN** 系统 SHALL 能将配置传递给 ModelRegistry 选择聊天模型 Builder

#### Scenario: 创建聊天生成配置

- **WHEN** 调用方为 chat ModelConfig 设置 `temperature`、`max_tokens` 或 `top_p`
- **THEN** 系统 SHALL 保留字段值供对应 chat Builder 映射；未设置字段 SHALL 保持为 `None`

#### Scenario: 拒绝 Embeddings 聊天生成配置

- **WHEN** 调用方在 `model_kind=embedding` 的 ModelConfig 设置任一聊天生成参数
- **THEN** 系统 SHALL 在创建模型前抛出 `ModelConfigError`

#### Scenario: 拒绝重复配置生成参数

- **WHEN** 调用方同时通过显式生成字段和 `options` 中的同名公共键配置某个生成参数
- **THEN** 系统 SHALL 抛出 `ModelConfigError` 并指出重复参数

#### Scenario: 校验生成参数取值

- **WHEN** 调用方设置负温度、非正整数 token 上限、布尔 token 上限或超出 0 到 1 的 top-p
- **THEN** 系统 SHALL 抛出 `ModelConfigError`

#### Scenario: 创建 Embedding 模型配置

- **WHEN** 调用方提供 `provider`、`model_kind=embedding` 和 `model_name`
- **THEN** 系统 SHALL 能将配置传递给 ModelRegistry 选择 Embeddings Builder

#### Scenario: 配置缺少必需字段

- **WHEN** ModelConfig 缺少 provider、model_kind 或 model_name
- **THEN** 系统 SHALL 在调用第三方 LangChain 构造函数前抛出可识别的配置错误

### Requirement: 共用 ModelRegistry 选择 Builder

系统 SHALL 提供一个共用 ModelRegistry，并 SHALL 使用 `(provider, model_kind)` 作为 Builder 查找键。

#### Scenario: 查找已注册的 Builder

- **WHEN** 请求已注册的 provider 和 model_kind 组合
- **THEN** ModelRegistry SHALL 返回该组合对应的 Builder

#### Scenario: 拒绝未注册的组合

- **WHEN** 请求未注册的 provider 和 model_kind 组合
- **THEN** ModelRegistry SHALL 抛出稳定的 unsupported model 错误，且不得隐式回退到其他组合

#### Scenario: 默认注册表保持无实例状态

- **WHEN** 多次使用默认 ModelRegistry 创建模型
- **THEN** Registry SHALL 查找 Builder 并创建运行时模型，但 SHALL NOT 将某次创建的模型实例作为全局共享实例保存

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

### Requirement: 支持模型 Provider

系统 SHALL 支持 `openai`、`openai_compatible`、`anthropic` 和 `ollama` 的已实现模型组合，并 SHALL 将 `openai_compatible` 作为独立 provider 处理。

#### Scenario: 创建 OpenAI 模型

- **WHEN** 配置 provider 为 `openai` 且请求已支持的 model_kind
- **THEN** 系统 SHALL 使用 OpenAI LangChain 适配器创建对应模型

#### Scenario: 映射各 Provider 的聊天生成参数

- **WHEN** 使用 OpenAI、OpenAI-compatible、Anthropic 或 Ollama chat Builder 创建带有显式生成默认值的模型
- **THEN** 系统 SHALL 将 `temperature` 和 `top_p` 映射到集成的同名参数，并分别将 `max_tokens` 映射到 ChatOpenAI 的 `max_tokens`（其请求字段为 `max_completion_tokens`）、ChatAnthropic 的 `max_tokens` 或 ChatOllama 的 `num_predict`

#### Scenario: 创建 OpenAI-compatible 模型

- **WHEN** 配置 provider 为 `openai_compatible`、提供 model_name 和 base_url
- **THEN** 系统 SHALL 使用 OpenAI 协议适配器创建模型，并 SHALL 将 base_url 传递给该适配器

#### Scenario: OpenAI-compatible 缺少地址

- **WHEN** provider 为 `openai_compatible` 但缺少必需的 base_url
- **THEN** 系统 SHALL 在调用 LangChain 前抛出配置错误

#### Scenario: 创建 Anthropic 或 Ollama 模型

- **WHEN** 配置 provider 为 `anthropic` 或 `ollama` 且请求已支持的 model_kind
- **THEN** 系统 SHALL 使用对应 LangChain 集成的 Builder 创建模型

### Requirement: 隔离业务配置与凭据

系统 SHALL 要求调用方传入已经解析的运行时配置，Model 模块 SHALL NOT 查询业务模块、业务 ORM 或凭据存储，且 SHALL NOT 持久化凭据。

#### Scenario: 使用业务发布快照创建模型

- **WHEN** execution 将已发布快照转换为 ModelConfig 并调用 create
- **THEN** Model 模块 SHALL 只使用传入配置创建模型，不根据业务模型 ID进行额外查询

#### Scenario: 诊断信息脱敏

- **WHEN** 配置校验或模型初始化失败
- **THEN** 抛出的错误和可记录的诊断信息 SHALL NOT 包含完整 API Key 或其他敏感凭据
