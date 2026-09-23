# AICore Model

`ModelConfig` 描述运行时模型实例化配置。字段是否实际传入 SDK 构造器，由对应 Builder 决定：

| 字段 | Builder 行为 |
|---|---|
| `provider` | 仅用于 ModelRegistry 选择 Builder，不传 SDK |
| `model_kind` | 仅用于选择 chat/embedding Builder 和校验，不传 SDK |
| `model_name` | 传为 SDK 的 `model` |
| `credential` | 非空时传为 `api_key`，Ollama Builder 当前不传凭据 |
| `base_url` | OpenAI/OpenAI-compatible/Ollama 非空时传入；OpenAI-compatible 必填；Anthropic Builder 当前不传 |
| `options` | 展开为 SDK 构造参数，必须由具体集成支持 |
| `thinking` | 由 Builder 转成 Provider 参数，详见下表 |
| `timeout` | 非空时传为 SDK 的 `timeout` |
| `retry_policy` | 当前支持 `max_retries`，传为支持该参数的集成的 `max_retries`；Ollama 当前不支持非空策略 |
| `temperature` | 聊天模型可选默认采样温度；非空时传给各 chat Builder 的 `temperature`；Embedding 不支持 |
| `max_tokens` | 聊天模型可选输出 token 上限；OpenAI/OpenAI-compatible 传 `max_tokens`（由 ChatOpenAI 映射为 `max_completion_tokens` 请求字段），Anthropic 传 `max_tokens`，Ollama 传 `num_predict`；Embedding 不支持 |
| `top_p` | 聊天模型可选 nucleus sampling 参数；非空时传给各 chat Builder 的 `top_p`；Embedding 不支持 |

上述生成参数默认为 `None`，表示不覆盖 LangChain/Provider 默认值。生成参数只能用于 `model_kind='chat'`；配置在 Embedding 上会抛出 `ModelConfigError`。当某参数同时通过显式字段和 `options` 同名键设置时，配置会被拒绝。字段取值是否受具体模型支持仍由目标 Provider 服务端决定。

## Thinking 映射

| Builder | `enabled=True` 映射 | `effort` 映射 |
|---|---|---|
| OpenAI | 无单独启用参数 | `reasoning_effort` |
| OpenAI-compatible | `extra_body.thinking={'type': 'enabled'}` | `reasoning_effort` |
| Anthropic | `thinking={'type': 'enabled'}` | `effort` |
| Ollama | `reasoning=True` 或 effort 字符串 | 同左 |

## 重试策略

```python
retry_policy={'max_retries': 3}
```

`max_retries` 必须是非负整数。空策略不覆盖各 LangChain 集成的默认行为。当前 LangChain OpenAI、OpenAI-compatible、Anthropic chat 和 OpenAI-compatible embedding 构造器可接收 `max_retries`；`ChatOllama` 没有通用重试参数，因此配置非空 `retry_policy` 时 Builder 明确报错，而不是静默忽略。

## 地址覆盖

对于 `provider='openai'`，设置 `base_url` 会将其传给 `ChatOpenAI` 或 `OpenAIEmbeddings`，覆盖 SDK 默认地址；省略则使用 SDK 默认 OpenAI endpoint。对于 `provider='openai_compatible'`，必须设置 `base_url`。此字段只决定请求目标，不会自动保证目标服务兼容所选模型或 thinking 参数。
