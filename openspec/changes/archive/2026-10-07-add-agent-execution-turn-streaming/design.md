## Context

BoAgent 已经具有 runtime spec 持久化、AICore 模型工厂、Agent Creator 和统一消息类型，但 Creator 当前返回底层框架对象，尚无供 execution 稳定调用的 `AgentRuntime` 协议。系统也没有负责装配 Agent、组织单轮上下文和将执行过程转换为公共事件的 execution 模块。

本次变更横跨 AICore、execution 和 HTTP 表现层。两个 turn API 都使用 SSE；debug 与 stream 必须共享相同执行路径，只通过事件可见性策略区分。当前没有会话持久化，`session_id` 只承担稳定的对话关联标识，为未来按会话加载历史保留契约。

## Goals / Non-Goals

**Goals:**

- 使用调用方选定的 runtime spec 装配模型和 AgentRuntime。
- 由 AICore 隔离 LangChain、LangGraph 和 DeepAgents 的执行差异。
- 在 Agent 执行前通过上下文管理器组织 prompt、未来历史/记忆和当前用户消息。
- 为 debug 和 stream 两个 API 提供统一 SSE 事件协议。
- 事件覆盖 AI 消息、Token 使用量、工具调用、工具结果和运行生命周期。
- 安全地解密 spec 中的模型凭据，并保证凭据不进入日志、事件和错误响应。
- 为未来工具、MCP、Skill 和会话历史扩展保留明确装配点。

**Non-Goals:**

- 不管理或实例化内置工具、MCP、Skill。
- 不创建会话表，不读取、保存或恢复历史消息。
- 不实现 SSE `Last-Event-ID`、事件补发或断点续传。
- 不实现 checkpoint、审批、暂停恢复或跨请求 Agent 状态缓存。
- 不修改 Agent 发布流程或 published spec 生成。

## Decisions

### 1. Execution 是统一装配与单轮执行边界

新增 `modules/execution`，负责加载上层已确定的 spec、调用 AICore 创建模型与 AgentRuntime、构建本轮上下文并输出平台事件。HTTP 层根据 `agent_id` 和接口语义解析受控 spec 路径；装配器不接受任意客户端文件路径，也不在核心转换逻辑中判断 draft 或 published。

选择该边界是因为模型、Agent、工具、MCP 和 Skill 最终都需要在一次执行中协调装配。单独建设一个孤立的 spec 转换器会将资源装配、上下文和执行事件分散到多个重复流程。

### 2. AICore 提供统一 AgentRuntime 协议

AICore Creator 创建底层框架 Agent 后 SHALL 返回实现统一协议的 AgentRuntime。协议至少支持异步完整调用和异步事件流：

```python
class AgentRuntime(Protocol):
    async def ainvoke(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResult: ...

    def astream(
        self,
        messages: Sequence[Message],
        *,
        context: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[RuntimeEvent]: ...
```

具体签名可按现有类型约束调整，但公共协议不能泄露底层框架类型。AICore 适配原始框架事件为平台 RuntimeEvent；execution 不使用框架类型分支。

相比让 execution 直接调用 Creator 返回的 `Any`，该方案能稳定支持 react、planning 和未来 Agent 类型，并集中处理框架事件差异。

### 3. Prompt 属于上下文，不属于 Agent 构建参数

AgentAssembler 只处理长期装配依赖：模型、未来工具/MCP/Skill 和经过明确映射的 Agent 创建选项。spec 的 `prompt` 不传给 Agent Creator。

ContextManager 在每轮执行前按以下逻辑组织平台消息：

```text
spec prompt messages
future session history
future memory/injected context
current human message
```

第一版只实现 prompt 和当前用户消息，历史及记忆来源为空。空 prompt 不产生消息。平台层保留 system 与 developer 的独立语义；如果当前 AICore 消息类型尚不能表达 developer role，应新增对应平台消息类型和 LangChain 适配，而不是在 spec 加载阶段永久拼接字符串。

### 4. session_id 是上下文关联标识

请求可携带 `session_id`；缺失时服务端在执行开始前生成。每个 SSE 事件均包含 `session_id`。每次 turn 另生成 `run_id`，用来区分同一 session 下的独立执行。

当前 `session_id` 不触发历史查询或状态缓存。未来 ConversationStore 可通过该标识向 ContextManager 提供历史，而无需改变 AgentRuntime 和 API 事件协议。

### 5. 两个 API 使用同一 SSE 执行链

接口为：

```text
POST /api/v1/agents/{agent_id}/turn/debug
POST /api/v1/agents/{agent_id}/turn/stream
```

二者均返回 `text/event-stream`，共享 AgentAssembler、ContextManager、AgentRuntime、事件适配和 SSE 编码。debug 模式允许额外的脱敏装配/上下文诊断事件；stream 模式只暴露面向调用方的运行事件。两种模式不得形成两套 Agent 执行实现。

接口挂在 Agent 资源下，但实现委托 execution 模块。权限检查沿用 Agent 所有者/管理员规则。debug 使用 draft spec；stream 的具体 spec 选择由 API 应用层明确解析并传给 execution，不进入 AgentAssembler。

### 6. 平台事件与 SSE envelope 分层

AICore RuntimeEvent 表达与 HTTP 无关的运行事件；execution 将其转换为公共 TurnEvent；表现层再编码为 SSE。每条 SSE 数据包含：

```json
{
  "schema_version": 1,
  "event_id": "run.id:1",
  "run_id": "run.id",
  "session_id": "session.id",
  "seq": 1,
  "kind": "message.delta",
  "data": {},
  "timestamp": "2026-10-07T00:00:00.000Z"
}
```

SSE 使用 `event: turn.chunk`，`id` 与 `event_id` 相同。`seq` 在单个 run 内严格递增。

公共事件类型至少包括：

- `run.started`
- `message.started`
- `message.delta`
- `message.completed`
- `usage`
- `tool.call.delta`
- `tool.call.completed`
- `tool.message`
- `run.completed`
- `run.failed`
- `run.cancelled`

`usage` 是独立事件，支持 `final` 标记。工具参数增量是字符串片段，只有 `tool.call.completed` 才提供完整参数对象。当前没有工具时不会生成虚假的工具事件。

### 7. 凭据只在模型装配边界解密

AgentAssembler 将 spec 模型字段显式映射到 AICore ModelConfig：`primary_model` 映射为 `model_name`，加密 `api_key` 经受控解密后映射为 `credential`，`base_url` 和已允许的 model config 字段显式映射。模型必须为 chat；缺失模型、解密失败或不支持的配置在调用 Creator 前产生稳定且脱敏的 execution 错误。

不得将完整 `model.config` 任意 `**` 透传，也不得将解密失败的值视作明文兼容输入。

### 8. 第一版拒绝未实现的资源装配

spec 中 `tools`、`mcps` 或 `skills` 非空时，第一版 SHALL 以明确的“不支持资源装配”配置错误终止，而不是静默忽略。空列表统一向 Creator 提供空工具集合。

这能避免 spec 声明资源而实际 Agent 缺失能力的错误表象。后续管理能力完成后，在 AgentAssembler 的既有装配点调用对应 AICore Factory。

### 9. 不实现 SSE 断点重试

事件保留 `event_id` 和 `seq` 以支持可观测性及未来演进，但本次不处理 `Last-Event-ID`，不设置诱导自动重放的 SSE `retry`，也不缓存或持久化事件。连接中断后客户端重新提交请求会产生新的 `run_id` 和新执行。

Provider 内部有限重试属于 ModelConfig retry policy，与 SSE 重连完全分离。

### 10. 连接取消传播到运行时

SSE 生成器检测客户端断开或任务取消时，应取消当前 AgentRuntime 流并执行本轮资源清理。若连接仍可写，可以输出 `run.cancelled`；连接已断开时只需完成内部取消和日志记录，不能假定事件已送达。

## Risks / Trade-offs

- [底层 Agent 框架流事件形状不同] → 在 AICore 为每种 Creator 提供 Runtime 适配，使用统一 RuntimeEvent 测试，禁止原始事件进入 API。
- [当前 session_id 容易被误解为已保存历史] → API 文档明确当前只作为关联标识，测试确保 execution 不查询会话存储。
- [debug 事件可能暴露敏感上下文] → 只返回计数、类型和脱敏诊断；禁止凭据、完整 prompt 和底层异常原文进入事件。
- [每轮重新创建 Agent 增加延迟] → 第一版优先保证无跨会话可变状态；后续仅在证明无状态且有稳定失效键时引入缓存。
- [非空资源列表暂时无法运行] → 明确失败优于静默降级，并在错误中指出尚未支持的资源类别。
- [客户端断线导致模型仍在执行] → 传播取消信号并在 finally 中释放资源；不承诺已生成事件的恢复。
- [POST SSE 无法直接使用浏览器原生 EventSource] → 前端使用 `fetch` 流读取 `text/event-stream`；POST 保留结构化请求体和鉴权能力。

## Migration Plan

1. 在 AICore 增加 AgentRuntime、运行结果和 RuntimeEvent 协议，并为现有 react/planning Creator 添加适配。
2. 新增 execution 模块，依次实现 spec 加载、模型/Agent 装配、上下文管理和 turn 编排。
3. 增加统一 SSE 编码及两个 Agent turn 路由，并注册 router。
4. 增加单元测试、路由流测试和敏感信息泄漏测试，再同步 execution API 文档。
5. 该变更不迁移数据库；回滚时移除新路由和 execution 模块，并恢复 Creator 的旧返回契约。

## Open Questions

- `turn/stream` 在 published spec 尚未生成前应明确返回未发布错误，还是临时使用 draft；实施前应按当前发布能力选择显式行为，禁止隐式回退。
- developer prompt 在 LangChain 目标版本中的角色表示需要在实现阶段验证；平台协议应保持独立 developer 语义。
- debug 额外事件的最小集合可在实现时根据可测试的诊断价值确定，但不得改变基础事件协议。
