## Why

BoAgent 已能持久化 Agent runtime spec，但尚未提供从指定 spec 装配模型与 Agent 并执行单轮对话的统一能力。当前需要建立 execution 模块，使调试和正常运行都通过同一套 AgentRuntime、上下文组织和事件转换流程输出 SSE，同时为未来会话历史、工具、MCP 和 Skill 注入保留稳定边界。

## What Changes

- 新增 execution 运行时装配能力：从调用方选定的 Agent spec 创建 AICore 模型和 AgentRuntime。
- 新增统一 `AgentRuntime` 运行协议，execution 不依赖具体 LangChain、LangGraph 或 DeepAgents 实例类型。
- 新增上下文管理规则：在调用 Agent 前组织 spec prompt、未来历史记录、记忆和当前用户消息；prompt 不参与 Agent 实例构建。
- 新增 `POST /api/v1/agents/{agent_id}/turn/debug` SSE 接口。
- 新增 `POST /api/v1/agents/{agent_id}/turn/stream` SSE 接口。
- 定义统一 SSE 事件 envelope 和 chunk 类型，覆盖 AI 消息、Token 使用量、工具调用、工具结果、运行完成、失败和取消事件。
- 生成并透传 `session_id`，为未来会话历史组织保留关联标识；当前不保存或读取会话记录。
- 当前仅装配大模型和 Agent，tools、MCP、Skill 暂不创建；相关事件结构预留但不伪造执行结果。
- 暂不实现 SSE 断点恢复、`Last-Event-ID` 补发或断线自动重试。

## Capabilities

### New Capabilities

- `agent-execution`: 从指定 runtime spec 装配模型与 AgentRuntime，组织单轮上下文并执行 Agent。
- `agent-turn-api`: 提供 debug 和 stream 两个 SSE turn API，以及统一运行事件和 chunk 协议。

### Modified Capabilities

- `aicore-agent`: 扩展 Agent Creator 的运行时结果协议，使 execution 可以通过统一 AgentRuntime 执行和流式消费 Agent，而不依赖底层框架对象。

## Impact

- 影响 `backend/boagent/modules/execution/` 新模块及其测试、HTTP 路由和依赖装配。
- 影响 `backend/boagent/core/aicore/agent/` 的运行时协议和 Creator 适配。
- 复用现有 `aicore.model`、Agent Creator、消息类型和 LangChain 消息适配器。
- 更新 `docs/modules/execution/api.md` 及相关架构/API 文档。
- 不新增会话表，不保存会话消息，不实现工具、MCP、Skill 的实际管理或装配，不实现 SSE 断点重试。 
