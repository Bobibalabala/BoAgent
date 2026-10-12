# aicore-thinking-messages Specification

## Purpose
TBD

## Requirements

### Requirement: Thinking 配置

系统 SHALL 在运行时 `ModelConfig` 中提供可选、不可变的 `ThinkingConfig`，至少包含 `enabled` 和可选的 `effort`，且未配置 thinking 时保持现有模型创建行为。

#### Scenario: 开启带强度的 thinking

- **WHEN** 调用方提供 `ThinkingConfig(enabled=True, effort='high')`
- **THEN** Model Builder SHALL 能根据 provider 将 thinking 配置映射为对应模型构造参数

#### Scenario: 关闭 thinking

- **WHEN** thinking 未提供或 `enabled=False`
- **THEN** Builder SHALL NOT 强制传递 provider 的 reasoning 参数

#### Scenario: Thinking 配置不可变

- **WHEN** 创建 ModelConfig 后尝试修改 ThinkingConfig 字段
- **THEN** 配置 SHALL 拒绝修改，避免实例化期间配置被改变

### Requirement: OpenAI thinking 参数映射

系统 SHALL 在 OpenAI Builder 中将启用的 thinking effort 映射为 `reasoning_effort`，并 SHALL 不将平台输出策略作为 OpenAI 模型构造参数。

#### Scenario: 映射 reasoning effort

- **WHEN** provider 为 `openai`、model_kind 为 `chat` 且 thinking enabled 并指定 effort
- **THEN** OpenAI LangChain 构造函数 SHALL 收到对应的 `reasoning_effort`

#### Scenario: 未指定 effort

- **WHEN** thinking enabled 但 effort 为 None
- **THEN** Builder SHALL 创建模型且 SHALL NOT 传递未定义的 reasoning_effort 值

### Requirement: OpenAI-compatible thinking 扩展

系统 SHALL 保留 OpenAI-compatible 模型的 provider-specific thinking 参数，并 SHALL 由 OpenAI-compatible Builder 根据统一 `ThinkingConfig` 生成该服务约定的参数；调用方 SHALL NOT 需要在 `options` 中重复配置由 Builder 管理的 thinking 字段。

#### Scenario: 使用统一 thinking 配置

- **WHEN** OpenAI-compatible ModelConfig 启用 ThinkingConfig 且 options 未配置 thinking 字段
- **THEN** Builder SHALL 自动生成服务所需的 thinking 请求参数

#### Scenario: 拒绝重复 thinking 配置

- **WHEN** ModelConfig 同时启用 ThinkingConfig 且 options.extra_body 已包含 thinking
- **THEN** Builder SHALL 抛出配置冲突错误，而不是静默选择其中一个来源

#### Scenario: 未提供 provider-specific thinking

- **WHEN** OpenAI-compatible 模型启用平台 ThinkingConfig 但 options 未提供服务特有参数
- **THEN** Builder SHALL 保留通用配置但 SHALL NOT 自动猜测或注入未知的 thinking 请求字段

### Requirement: 平台统一 AI 消息

系统 SHALL 提供独立于 LangChain 的消息类型，并 SHALL 至少表达文本、reasoning、tool calls、usage、finish reason 和 metadata。

#### Scenario: 创建普通 AI 消息

- **WHEN** 调用方创建带文本内容的 AI 消息
- **THEN** 消息 SHALL 通过 `boagent.core.aicore.model.message` 暴露，并 SHALL 能保存独立的 content 和 metadata

#### Scenario: 保存 reasoning 与文本

- **WHEN** AI 消息同时包含 reasoning 和最终文本
- **THEN** 消息 SHALL 将 reasoning 与 content 保存在不同字段，且 SHALL NOT 将两者拼接成一个文本字段

#### Scenario: 创建流式消息增量

- **WHEN** LangChain 流式返回文本或 reasoning 增量
- **THEN** 平台 SHALL 能用 AIMessageChunk 分别保存 `content_delta` 和 `reasoning_delta`

### Requirement: LangChain 消息转换

系统 SHALL 提供 LangChain 消息与平台消息之间的集中转换函数，业务层 SHALL NOT 需要读取 provider-specific 的 LangChain 字段。

#### Scenario: 转换 LangChain AIMessage

- **WHEN** 收到包含文本、tool calls 或 additional kwargs 的 LangChain AIMessage
- **THEN** 转换函数 SHALL 返回对应的平台 AIMessage，并保留可识别的结构化内容

#### Scenario: 转换 reasoning 内容块

- **WHEN** LangChain 消息内容块使用 reasoning、thinking 或 reasoning_content 类型之一
- **THEN** 转换函数 SHALL 将其规范化到平台消息的 reasoning 字段

#### Scenario: 转换 LangChain AIMessageChunk

- **WHEN** LangChain 流式消息块包含文本或 reasoning 内容
- **THEN** 转换函数 SHALL 返回 AIMessageChunk，并将两类增量分别放入对应字段

#### Scenario: 转换无 reasoning 的消息

- **WHEN** LangChain 消息不包含可识别 reasoning
- **THEN** 转换函数 SHALL 返回空 reasoning，不得生成虚假的思考文本

#### Scenario: 平台消息回传 LangChain

- **WHEN** Agent 或其他运行时需要将平台 HumanMessage、SystemMessage、AIMessage 或 ToolMessage 传给 LangChain
- **THEN** 转换函数 SHALL 创建对应的 LangChain 消息对象

### Requirement: 消息安全边界

系统 SHALL 不得在平台消息、metadata 或转换错误中暴露完整模型凭据、Authorization Header 或敏感配置。

#### Scenario: 转换包含附加元数据的消息

- **WHEN** LangChain 消息包含 provider 附加字段
- **THEN** 转换函数 SHALL 只保留允许的结构化元数据，不复制敏感字段
