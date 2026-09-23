## Why

`ModelConfig` 当前将生成参数藏在通用 `options` 映射中，调用方缺少统一、可发现的模型默认生成配置入口。显式开放 `temperature`、`max_tokens` 和 `top_p` 可以让常见聊天模型设置更易理解，同时保留 `options` 承载 Provider 专属配置。

## What Changes

- 在 `ModelConfig` 增加可选的 `temperature`、`max_tokens` 和 `top_p` 字段，未设置时保持 LangChain/Provider 默认行为。
- 将这些字段映射到支持的 chat Builder；按 LangChain 集成的参数名称转换 token 上限，并避免对不支持的模型类型静默忽略。
- 明确字段与 `options` 中同名参数的冲突行为，并同步 AICore Model 设计文档和测试。

## Capabilities

### New Capabilities

- `aicore-model-config`: Define explicit chat generation defaults in ModelConfig and their provider-specific mapping.

### Modified Capabilities

- `aicore-model`: Extend runtime model configuration with validated chat generation defaults and provider-specific mappings.

## Impact

- `backend/boagent/core/aicore/model/config.py` 及 Anthropic、Ollama、OpenAI、OpenAI-compatible Builders。
- AICore Model 设计文档与配置/Builder 单元测试。
- 不增加依赖；影响 `ModelConfig` 的 Python 配置 API。
