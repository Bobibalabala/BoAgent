## Why

当前 AICore Model 模块可以创建 LangChain 模型，但没有统一的 thinking 配置，也没有平台自己的 AI 消息类型。不同模型或兼容服务返回的 reasoning 字段和流式消息块格式可能不同，业务层如果直接读取 LangChain 对象就会与供应商和框架耦合，无法稳定处理 thinking 与最终文本的分离。

现在补充 ThinkingConfig 和统一消息转换边界，为后续 execution 的 reasoning 输出、流式事件和 Agent 装配提供稳定基础。

## What Changes

- 在 `ModelConfig` 中增加可选、不可变的 `ThinkingConfig`，支持 `enabled` 和 `effort`。
- OpenAI Builder 将 thinking effort 映射为 `reasoning_effort`；OpenAI-compatible 保留 provider-specific options，不强行假设统一协议。
- 新增 `aicore.model.message`，定义 BoAgent 自己的 AI 消息、消息增量、工具调用和 usage 类型。
- 集中实现 LangChain 消息/消息块到平台消息类型的转换，统一识别 reasoning、文本、tool calls、finish reason 和 usage。
- 为业务层提供平台消息类型入口，避免业务代码直接导入 LangChain message 类型。
- 支持 reasoning 与最终文本分离，为后续 `none`、`summary`、`stream`、`metadata` 输出策略预留转换能力。
- 增加 thinking 配置、provider 参数映射、消息转换和 reasoning 流式增量测试。

## Capabilities

### New Capabilities

- `aicore-thinking-messages`: 提供 thinking 配置、provider 映射和统一 AI 消息/流式消息转换能力。

### Modified Capabilities

- `aicore-model`: 扩展模型运行时配置和 OpenAI Builder 的 thinking 参数行为。

## Impact

- 影响 `backend/boagent/core/aicore/model/config.py` 和 OpenAI/OpenAI-compatible Builder。
- 新增 `backend/boagent/core/aicore/model/message.py` 及相关类型/转换测试。
- 不新增 API、数据库表或业务模块，不实现 execution/WebSocket 事件编排。
- 业务层未来通过 AICore 消息类型消费 reasoning 和文本，不直接依赖 LangChain 消息类。
- 当前只处理模型消息转换和配置；实际是否向用户输出 reasoning 由后续 execution 输出策略决定。
