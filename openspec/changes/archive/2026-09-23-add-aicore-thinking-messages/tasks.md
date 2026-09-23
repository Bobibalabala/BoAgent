## 1. Thinking 配置

- [x] 1.1 在 `model/config.py` 增加不可变 `ThinkingConfig`、effort 类型和 ModelConfig thinking 字段，保持未配置时的兼容行为
- [x] 1.2 增加 ThinkingConfig 的字段校验、导出和配置单元测试
- [x] 1.3 更新 OpenAI Builder，将 enabled/effort 映射为 `reasoning_effort`，并测试关闭/缺省/覆盖行为
- [x] 1.4 更新 OpenAI-compatible Builder，根据 ThinkingConfig 自动生成服务参数；拒绝 `options.extra_body.thinking` 重复配置并增加测试

## 2. AICore 统一消息模型

- [x] 2.1 创建 `aicore/message/`，实现 `types.py` 中的 Message、HumanMessage、SystemMessage、AIMessage、ToolMessage 和 AIMessageChunk
- [x] 2.2 在 `aicore/message/types.py` 实现 ToolCall、ToolCallDelta、Usage 等消息值对象，保持 reasoning 与 content 分离
- [x] 2.3 在 `aicore/message/langchain.py` 实现 LangChain AIMessage/AIMessageChunk 及其他基础消息到平台消息的转换
- [x] 2.4 在 `aicore/message/langchain.py` 实现 reasoning、thinking、reasoning_content 内容块和 additional_kwargs 的规范化解析
- [x] 2.5 在 `aicore/message/langchain.py` 实现平台消息到 LangChain 消息的转换，限制转换 metadata，避免泄露敏感字段
- [x] 2.6 从 `aicore/message/__init__.py` 导出统一消息类型和转换函数，并移除 `model/__init__.py` 的消息导出

## 3. 测试与验证

- [x] 3.1 测试普通文本、reasoning 与文本分离、tool calls、usage 和 finish reason
- [x] 3.2 测试 LangChain 流式 chunk 的 content_delta 和 reasoning_delta 转换
- [x] 3.3 测试无 reasoning、未知内容块和 provider 附加字段的保守处理
- [x] 3.4 测试平台消息回传 LangChain 消息及敏感 metadata 过滤
- [x] 3.5 运行 `python3 ../scripts/check_imports.py`
- [x] 3.6 运行 `python -m pytest tests/ -m "not integration" -v --tb=short` 并修复回归问题
