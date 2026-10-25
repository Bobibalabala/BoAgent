## Context

当前 SSE 后端在收到 `on_tool_start` 时只发出名称和输入，没有提供可与 `on_tool_end` 结果稳定对应的调用 ID。前端对结果关联失败时会创建另一条已完成记录，而原记录仍处于运行状态。另一方面，前端把一轮消息按 assistant message ID 聚合，并将工具调用固定插入 assistant 消息之前，因此无法表达流式文本与多个工具调用的交错顺序。

现有系统已经有单调递增的 SSE `event_seq`、模型工具调用 ID、LangChain tool start/end 事件和针对工具 ID 的前端聚合逻辑。设计应利用现有协议，避免增加新 endpoint 或持久化数据模型。

## Goals / Non-Goals

**Goals:**

- 让工具调用的开始、完整参数和结果通过稳定标识关联；每个结果仅结束其对应工具调用的加载状态。
- 前端按 SSE 事件顺序呈现 assistant 文本片段和工具调用，允许同一轮出现多个按顺序排列的文本段和调用。
- 保留工具详情展开、失败状态、reasoning 隔离、滚动跟随和既有 debug/stream 事件 envelope。
- 测试多工具关联以及文本/工具交错事件的 reducer 与展示行为。

**Non-Goals:**

- 不在两个工具调用之间合成或推断 Agent 没有输出的文本。
- 不改变 Agent 生成工具调用的调度或并行语义；UI 只反映实际到达的事件顺序。
- 不改变请求 API、会话/Turn 持久化结构、重连行为或模型提示。

## Decisions

### 1. 依据模型 run ID 关联消息与工具调用生命周期

每个 LangChain `on_chat_model_stream` 的 `run_id` 唯一标识一次模型调用。AICore 为每个首次观察到的模型 run 发出 `message.started`，其后该 run 的文本/思考 chunk 均携带相同 `message_id`；下一次模型调用使用新的消息 ID，因此前端可按事件到达顺序呈现工具前后的 assistant 文本段。

工具 `on_tool_start` / `on_tool_end` 的 `run_id` 标识工具执行本身，不等于模型 `tool_call_id`。LangChain 工具事件可携带 `tool_call_id`，开始事件会将该字段存入 run info；若 `on_tool_end` 未在公开事件中透传此字段，AICore 工具包装器需在执行边界捕获 ID，并以工具 run ID 为键保存在该次运行上下文的映射中。工具开始、完成和结果事件都引用同一 `tool_call_id`。不能从工具 run 的 `parent_ids` 推导模型调用 ID，也不能依赖工具名匹配。

备选方案是在 SSE router 按工具名称或开始顺序猜测关联。该方式在并行、同名或重复调用时会串错结果，因此不采用。

### 2. 以有序消息段作为调试流的呈现单元

`on_chat_model_stream` may carry both ordinary assistant text and tool-call argument deltas in the same chunk. When a chunk contains tool calls, AICore SHALL emit its `tool.call.delta` events and MUST NOT emit the accompanying content as an assistant answer segment; model reasoning remains subject to the existing debug-only policy. The SSE router assigns the model run's `message_id` to each tool delta so the frontend can aggregate the pending call before execution starts. The first visible call row is inserted at that event position with a loading state; subsequent parameter and result events update the same row in place.

The frontend aggregates assistant text by assistant `message_id`, so different model runs correspond to different message records. Tool calls first appear at their stream position, and subsequent parameters/results update the record without moving it. Thus an actual sequence like `assistant run A → tool 1 → assistant run B → tool 2 → assistant run C` is displayed in that same order. Reasoning remains separately presented and associated by message ID.

`message.completed` 更新该 message 的最终状态，不重排此前收到的工具调用或文本段。最终全文若仅作为完成事件到达，则创建/填充该 assistant 消息；已有 delta 时不得重复追加。

备选方案是保留一条 assistant 气泡并把工具嵌入 Markdown 内容。SSE 事件不提供稳定文本偏移/锚点，无法可靠嵌入，因此按 run 和事件序列显示独立段落。

### 3. 事件顺序以服务器发出的 SSE 顺序为准

execution router 维持单调递增的 `event_seq`，并在运行时事件被消费时立即编码输出；前端不得按工具 ID、完成时间、名称或消息类别二次排序。并行工具事件按实际到达并发出的顺序呈现，而不是假装为模型生成说明后串行发起。

### 4. 保持局部改动并以既有测试栈验证

更新 AICore runtime event 适配、execution SSE 事件归一化、前端 reducer 类型和 `DebugPanel`，沿用 Python 与 Vitest 测试。无需迁移，协议新字段为兼容性扩展；缺少可选关联 ID 的旧/非标准事件应保留原有可显示行为，但不能误关联到其他活动调用。

## Risks / Trade-offs

- [工具结果事件可能不透传调用 ID] → 优先读取 LangChain 事件中的 `tool_call_id`；若 `on_tool_end` 不提供，则通过工具执行包装器捕获从 LangChain `BaseTool.arun(tool_call_id=...)` 传入的调用 ID，以工具 run ID 为键建立映射。映射不唯一时不猜测，覆盖不同/同名并发调用的测试。
- [工具事件与模型增量事件的可观察顺序受框架调度影响] → 规范为服务器观察到的 SSE 序列，不宣称它代表模型计划中的因果顺序。
- [模型工具调用 delta 在参数未完成前已经产生 UI 记录] → 记录以调用 ID 为稳定 key，后续 completed/start/result 事件只补全字段和状态，不创建重复行。
- [分段 assistant 消息改变既有单气泡观感] → 按模型 run 分段；同一 run 的增量仍聚合为一条 Markdown 内容，reasoning 与普通消息视觉约定保持不变。

## Migration Plan

1. AICore 在首次观察到每个 LangChain chat-model `run_id` 时发出 `message.started`，同 run 的 chunk 以该消息 ID 发出；工具开始/结束分别由工具 `run_id` 追踪，公开结果优先使用 ToolMessage 携带的模型 `tool_call_id`，失败事件使用 LangChain callback 提供的 `tool_call_id`。
2. execution router 按运行事件顺序编码和转发，不再假定整轮只有一个 assistant message ID；完成事件按每个消息 ID 聚合的内容收尾。
3. 更新前端消息类型与 reducer，按消息 ID 聚合 assistant 文本，工具事件首次出现时按当前尾部插入，后续状态更新不改变其位置。
4. 更新 `DebugPanel` 与测试，验证多工具结果分别结束加载，以及“文本 A、工具 A、文本 B、工具 B、最终文本”的呈现顺序。
5. 运行前端相关测试、后端相关测试及项目要求的导入检查。

回滚时可恢复原 reducer 与 runtime 映射；新增 SSE 字段为可选，不要求数据迁移或客户端同步发布。

## Open Questions

- 现有 LangChain 事件是否始终能从工具 run 的 parent metadata 取得模型 tool call ID，需要由实现和 fake runtime 测试确认。若特定 Agent 实现不提供父链关联，必须采用其可用的稳定调用索引/ID，不能退化为仅按同名并发关联。
