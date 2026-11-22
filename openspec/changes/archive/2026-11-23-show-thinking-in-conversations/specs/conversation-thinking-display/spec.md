## ADDED Requirements

### Requirement: 正式对话 SHALL 展示允许的 reasoning

正式对话 SHALL 接收并聚合 SSE `message.delta` 中允许展示的 `reasoning_delta`，将 reasoning 作为独立消息段显示在对应 assistant 回答之前。reasoning 首次出现时 SHALL 默认展开并实时显示，用户 SHALL 能够在输出过程中通过带有 `aria-expanded` 与 `aria-controls` 的可访问控制随时折叠或重新展开；用户主动折叠后，后续流式增量 SHALL 不得自动重新展开。reasoning SHALL 使用与 assistant 内容相同的安全 Markdown 渲染边界。

#### Scenario: 正式流只有 reasoning 增量

- **WHEN** 正式 Agent 流产生包含非空允许 `reasoning_delta` 但没有 `content_delta` 的 `message.delta`
- **THEN** 后端 SHALL 转发该事件，前端 SHALL 创建并显示一个默认展开的 reasoning 消息，且 SHALL NOT 创建空 assistant 气泡

#### Scenario: 正式流同时产生 reasoning 与回答

- **WHEN** 正式流产生同一 assistant message 的 reasoning 增量和回答文本增量
- **THEN** 前端 SHALL 将 reasoning 聚合为独立消息并显示在 assistant 回答之前，且 SHALL NOT 将两者拼接到同一个 content 字段

#### Scenario: 展开正式 reasoning

- **WHEN** 用户激活正式对话中 reasoning 的展开控制
- **THEN** UI SHALL 展开对应 reasoning 内容，更新 `aria-expanded`，并保持 assistant 回答内容不变

#### Scenario: 正式流没有 reasoning

- **WHEN** 正式 Agent 流只产生普通回答文本
- **THEN** 正式对话 SHALL 只显示 assistant 回答，不显示空的 reasoning 容器

### Requirement: Debug 与正式对话 SHALL 使用一致的 reasoning 展示策略

Debug 和正式对话 SHALL 仅展示平台消息转换层输出的允许 reasoning 摘要，均 SHALL 在 reasoning 首次出现时默认展开并实时显示，支持可访问的折叠/展开操作，并 SHALL 将 reasoning 放置在对应 assistant 输出之前。用户主动折叠后，后续流式增量 SHALL 不得自动重新展开。前端 SHALL NOT 从普通回答文本、provider-specific 未识别字段或原始标签中猜测 reasoning。

#### Scenario: Debug reasoning 默认展开

- **WHEN** Debug 流收到允许展示的 reasoning 增量
- **THEN** Debug workspace SHALL 显示一个默认展开的思考过程控件，并 SHALL 保留现有消息顺序和流式聚合

#### Scenario: 两条链路使用相同可见性边界

- **WHEN** provider 返回未被平台消息转换层识别为允许展示的 reasoning 内容
- **THEN** Debug 和正式对话均 SHALL 不展示该内容

#### Scenario: reasoning 与工具调用交错

- **WHEN** Agent 流在 reasoning、tool call 和 assistant 文本之间交错发送事件
- **THEN** Debug 和正式对话 SHALL 按事件顺序保留 reasoning 与工具消息的相对位置，并 SHALL 不把 reasoning 并入工具参数、工具结果或 assistant 文本

### Requirement: 对话输出接近底部时 SHALL 自动跟随最新内容

正式对话和 Debug 的消息视口 SHALL 在用户位于底部或底部阈值内时，随着 assistant 文本、reasoning 和工具消息内容增长自动滚动到最新内容。用户主动向上滚动超过阈值后，视口 SHALL 暂停自动跟随，继续收集新内容但不得改变用户当前阅读位置；用户回到底部后 SHALL 恢复自动跟随。

#### Scenario: thinking 增量到达底部视口

- **WHEN** 用户位于对话消息区域底部阈值内，且新的 thinking 内容流式到达
- **THEN** 消息区域 SHALL 自动滚动，使最新 thinking 内容保持可见

#### Scenario: 用户阅读历史时暂停跟随

- **WHEN** 用户向上滚动并离开底部阈值，且随后继续产生 thinking 或回答增量
- **THEN** 消息区域 SHALL 保持用户当前滚动位置，不得强制跳回最新内容

#### Scenario: 回到底部后恢复跟随

- **WHEN** 用户重新滚动到底部阈值内
- **THEN** 后续 thinking、回答或工具消息增量 SHALL 再次自动滚动到最新内容


系统 SHALL 只在当前 SSE 流的前端内存状态中聚合 reasoning。正式 Session/Turn 的 query、answer、历史详情接口和后续 runtime context SHALL NOT 持久化、恢复或重新注入 reasoning。

#### Scenario: 完成正式 turn

- **WHEN** 正式 turn 完成且包含 reasoning 与 assistant 回答
- **THEN** 持久化 answer SHALL 只包含现有回答文本 block 和工具调用数据， SHALL NOT 包含 reasoning 字段或 reasoning 文本

#### Scenario: 恢复正式历史

- **WHEN** 用户刷新页面或重新打开包含 thinking 的正式 Session
- **THEN** 历史恢复 SHALL 只显示已持久化的用户消息、assistant 回答和既有工具信息， SHALL NOT 重建 reasoning 消息

#### Scenario: Debug 不写入正式历史

- **WHEN** Debug turn 产生 reasoning 内容
- **THEN** reasoning SHALL 只存在当前 Debug workspace 的运行时状态，且 SHALL NOT 创建或修改正式 Session/Turn 历史

## MODIFIED Requirements

### Requirement: Turn streams SHALL represent AI messages and usage

The public event protocol SHALL support `message.started`, `message.delta`, `message.completed`, and `usage`. AI text and permitted reasoning increments SHALL use delta fields; complete message events SHALL carry the assembled message and finish reason; token usage SHALL be a separate event with input, output, total, optional reasoning token counts, and a final indicator. For both published stream mode and debug mode, the SSE router SHALL emit a `message.delta` whenever a message contains a non-empty permitted `reasoning_delta`, even when `content_delta` is empty. The router SHALL continue excluding reasoning that is not permitted by the configured public diagnostic policy.

#### Scenario: Stream AI text increments

- **WHEN** AgentRuntime produces AI text chunks
- **THEN** the API SHALL emit ordered `message.delta` events identifying the AI message and carrying `content_delta`

#### Scenario: Stream permitted reasoning without text

- **WHEN** AgentRuntime produces a non-empty permitted `reasoning_delta` and an empty `content_delta`
- **THEN** both published and debug SSE streams SHALL emit an ordered `message.delta` carrying `reasoning_delta`, and SHALL NOT require a non-empty assistant text delta

#### Scenario: Suppress non-permitted reasoning

- **WHEN** the runtime produces reasoning content that is not allowed by the configured public diagnostic policy
- **THEN** the API SHALL omit that reasoning from SSE payloads for both modes and SHALL NOT expose it through a different event or field

#### Scenario: Emit a completed AI message

- **WHEN** an AI response finishes
- **THEN** the API SHALL emit `message.completed` containing the message identifier, assistant role, complete content, tool calls, and finish reason; a model run that emitted only tool-call deltas does not emit an empty assistant completion

#### Scenario: Emit final usage

- **WHEN** final model usage becomes available
- **THEN** the API SHALL emit a `usage` event containing normalized token counts and `final` equal to true
