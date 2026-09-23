## 1. 配置与 Builder 映射

- [x] 1.1 在 `ModelConfig` 增加可选的 `temperature`、`max_tokens`、`top_p` 字段，并校验 embedding 及与 `options` 同名重复配置
- [x] 1.2 在 OpenAI 和 OpenAI-compatible chat Builder 中映射生成参数，按当前集成将 `max_tokens` 映射为 `max_completion_tokens`
- [x] 1.3 在 Anthropic 和 Ollama chat Builder 中映射生成参数，将 `max_tokens` 分别映射为 `max_tokens` 和 `num_predict`
- [x] 1.4 对 Builder 不支持的显式生成参数抛出清晰的 `ModelConfigError`，并保留 `None` 时不传参数的默认行为

## 2. 测试与文档

- [x] 2.1 增加配置校验及四类 chat Builder 参数映射、未配置和不支持场景的单元测试
- [x] 2.2 更新 AICore Model 设计文档，记录字段语义、Provider 映射、chat-only 约束及冲突行为
- [x] 2.3 运行 AICore Model 单元测试、完整非集成测试和后端导入检查
