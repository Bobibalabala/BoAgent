## 1. AICore Runtime 协议

- [x] 1.1 定义 framework-independent `AgentRuntime`、完整结果和标准运行事件类型，覆盖 AI 消息、usage、工具调用、工具结果、完成、失败和取消。
- [x] 1.2 为现有 react 和 planning Creator 增加 AgentRuntime 适配，使其支持异步完整调用和异步事件流。
- [x] 1.3 增加 AICore RuntimeEvent 与平台消息之间的转换测试，确保不暴露具体框架对象和敏感字段。

## 2. Execution 装配与上下文

- [x] 2.1 创建 `modules/execution` 模块结构、领域错误和依赖装配入口。
- [x] 2.2 实现受控 spec 加载、结构校验和模型配置适配，支持 provider、model kind、primary model、base URL、model config 与加密 API Key 解密。
- [x] 2.3 实现 AgentAssembler，通过 AICore 创建 chat 模型和 AgentRuntime；拒绝 embedding、缺失模型、无效凭据和非空 tools/mcps/skills。
- [x] 2.4 实现 ContextManager，将 spec prompt 和当前用户消息转换为有序平台消息，保留历史和记忆注入扩展点且不把 prompt 传入 Agent Creator。
- [x] 2.5 实现 TurnService，生成 session_id/run_id，组装一次 turn，处理完整调用、事件流、取消和资源清理。
- [x] 2.6 为装配、上下文顺序、session_id 语义、模型错误、资源拒绝和敏感信息脱敏编写单元测试。

## 3. Turn SSE API

- [x] 3.1 定义 turn 请求 schema、运行事件 envelope 和 debug/stream 模式配置。
- [x] 3.2 实现 SSE 编码器，输出 `event: turn.chunk`、事件 ID、单调 seq 和 JSON envelope。
- [x] 3.3 实现 `POST /api/v1/agents/{agent_id}/turn/debug`，使用统一 execution pipeline 并允许脱敏调试事件。
- [x] 3.4 实现 `POST /api/v1/agents/{agent_id}/turn/stream`，使用统一 execution pipeline 并输出公共运行事件。
- [x] 3.5 接入 Agent 权限、Agent spec 版本解析和受控 spec 路径选择；不在装配器内判断 draft/published。
- [x] 3.6 在应用入口注册 execution router，并补充 API 文档 `docs/modules/execution/api.md`。
- [x] 3.7 编写 SSE 路由测试，覆盖 session/run 标识、AI delta、工具事件结构、生命周期事件、错误脱敏和取消行为。

## 4. 验证与文档

- [x] 4.1 明确文档中的当前限制：不保存会话、不读取历史、不做 Last-Event-ID 重放和断点重试。
- [x] 4.2 运行后端导入检查和非集成测试，修复发现的问题。
- [x] 4.3 检查 AICore、execution、API 文档和 OpenSpec 规范之间的协议字段一致性。
