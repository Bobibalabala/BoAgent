## ADDED Requirements

### Requirement: Debug workspace SHALL expose first-token feedback and structured message presentation
调试工作区 SHALL 在首 token 到达前提供动态等待反馈，并 SHALL 将 reasoning 放在对应 assistant 输出之前。该展示优化 SHALL 保持既有 SSE 消费、session_id 复用、消息聚合、自动跟随滚动、独立 composer 和取消能力不变。

#### Scenario: Existing debug protocol remains unchanged
- **WHEN** 用户开始首轮或后续调试请求
- **THEN** 客户端继续使用现有 POST SSE endpoint，首次请求不发送 session_id，后续请求只复用服务端返回的 session_id

#### Scenario: Message presentation does not mutate editor state
- **WHEN** 调试流产生等待状态、reasoning 或 Markdown assistant 输出且编辑器存在未保存修改
- **THEN** 调试工作区只更新自身消息状态，不修改编辑器表单值或 dirty 状态

### Requirement: Debug messages SHALL aggregate normalized runtime events
The debug workspace SHALL aggregate runtime envelopes into distinct human, AI, reasoning, tool-call, tool-result, usage, status, completed, failed, and cancelled presentation states. Incremental content SHALL update an existing logical message instead of creating one message per chunk. Reasoning content SHALL be presented before its corresponding AI answer and SHALL remain collapsed by default.

#### Scenario: Render human input
- **WHEN** a debug request is accepted
- **THEN** the workspace displays the submitted text as one human message

#### Scenario: Aggregate AI deltas
- **WHEN** multiple `message.delta` events identify the same assistant message
- **THEN** the workspace appends their content in delivery order to one AI message and renders the accumulated content as safe Markdown

#### Scenario: Display reasoning before answer
- **WHEN** a message delta contains an allowed `reasoning_delta`
- **THEN** the workspace displays the reasoning content separately before the final AI answer, keeps it collapsed by default, and provides an accessible directional disclosure control

#### Scenario: Aggregate tool calls and results
- **WHEN** tool call delta, completion, or result events are received
- **THEN** the workspace correlates them by tool call identifier and displays arguments and result status separately from AI text

#### Scenario: Display usage
- **WHEN** a usage event is received
- **THEN** the workspace updates token usage for the active run without presenting credentials or raw provider diagnostics

#### Scenario: Display terminal state
- **WHEN** `run.completed`, `run.failed`, or `run.cancelled` is received
- **THEN** the workspace marks the active run terminal, preserves received messages, removes any first-token waiting state, and makes a subsequent message possible

### Requirement: Debug workspace SHALL communicate first-token waiting state
The debug workspace SHALL show a dynamic loading indicator with accessible status text while a run is active and no non-empty assistant or reasoning content has arrived. It SHALL hide that indicator after the first valid content delta or terminal event.

#### Scenario: Waiting before output
- **WHEN** a run is active after the human message and no assistant or reasoning content has arrived
- **THEN** the viewport shows a dynamic loading indicator and accessible waiting text

#### Scenario: Waiting ends at first content
- **WHEN** a non-empty assistant or reasoning delta arrives
- **THEN** the waiting indicator is hidden while the received message remains visible

### Requirement: Debug messages SHALL render Markdown without executing raw HTML
Assistant and reasoning presentation SHALL render Markdown/GFM content for common structured text, including lists, links, code blocks, and tables, while raw HTML from model output SHALL NOT be executed.

#### Scenario: Render Markdown answer
- **WHEN** an assistant message contains Markdown or GFM syntax
- **THEN** the workspace renders the syntax as structured, readable content within the message container

#### Scenario: Reject executable raw HTML
- **WHEN** an assistant message contains raw HTML markup
- **THEN** the markup is not executed as DOM content and the workspace remains safe and usable
