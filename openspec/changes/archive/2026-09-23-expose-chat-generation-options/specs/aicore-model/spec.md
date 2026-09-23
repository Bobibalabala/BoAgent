## MODIFIED Requirements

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
