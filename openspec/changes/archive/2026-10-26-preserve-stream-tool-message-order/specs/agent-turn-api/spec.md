## MODIFIED Requirements

### Requirement: Turn streams SHALL represent AI messages and usage
The public event protocol SHALL support `message.started`, `message.delta`, `message.completed`, and `usage`. Each distinct LangChain chat-model run SHALL be represented by its own stable assistant `message_id`; `message.started` SHALL precede that run's deltas when the runtime exposes run boundaries. AI text and permitted reasoning increments SHALL use delta fields; complete message events SHALL carry the assembled message and finish reason; token usage SHALL be a separate event with input, output, total, optional reasoning token counts, and a final indicator.

#### Scenario: Stream AI text increments
- **WHEN** AgentRuntime produces AI text chunks for a model run
- **THEN** the API emits ordered `message.delta` events identifying that run's assistant message and carrying `content_delta`

#### Scenario: Start a distinct message for each model run
- **WHEN** the Agent invokes the chat model again after a tool result
- **THEN** the API emits a new `message.started` with a distinct `message_id` before deltas from that model run, without changing IDs on previous run events

#### Scenario: Emit a completed AI message
- **WHEN** an AI response finishes
- **THEN** the API emits `message.completed` containing the message identifier, assistant role, complete content, tool calls, and finish reason; a model run that emitted only tool-call deltas does not emit an empty assistant completion

#### Scenario: Emit final usage
- **WHEN** final model usage becomes available
- **THEN** the API emits a `usage` event containing normalized token counts and `final` equal to true

#### Scenario: Limit reasoning visibility
- **WHEN** the runtime produces reasoning content
- **THEN** stream mode does not expose private reasoning by default and debug mode only exposes reasoning allowed by the configured public diagnostic policy

### Requirement: Turn streams SHALL represent tool calls and tool results
The public event protocol SHALL define `tool.call.delta`, `tool.call.completed`, and `tool.message` events. Argument deltas SHALL remain string fragments until a completed tool call provides a complete argument object. Each tool call lifecycle event SHALL carry a stable `tool_call_id` that identifies the originating model tool call when available. Tool result events SHALL correlate to exactly the originating call and state completion or failure; execution adapters MUST NOT correlate ambiguous or concurrent calls by tool name alone. All events SHALL be emitted in the order observed by the server, with monotonically increasing `event_seq` values.

#### Scenario: Stream tool call arguments
- **WHEN** AgentRuntime produces an incremental tool call with an identifier
- **THEN** the API emits `tool.call.delta` with message ID, tool call ID, index, optional name, and `arguments_delta`

#### Scenario: Complete a tool call
- **WHEN** the runtime has the full tool name and arguments for a call
- **THEN** the API emits `tool.call.completed` with the same `tool_call_id` and the complete structured arguments

#### Scenario: Emit a tool result
- **WHEN** a tool invocation returns or fails
- **THEN** the API emits `tool.message` with the originating `tool_call_id`, tool name, content, and a completed or failed status, matching only that call's earlier lifecycle events

#### Scenario: Keep concurrent calls distinct
- **WHEN** two active calls use the same tool name and their results arrive independently
- **THEN** each result retains its own `tool_call_id` and cannot complete the other call

#### Scenario: Preserve observed event order
- **WHEN** assistant text and multiple tool lifecycle events are emitted during one turn
- **THEN** the server sends them in observed runtime order with strictly increasing `event_seq` values and does not group events by type or tool name

#### Scenario: Do not fabricate tool events
- **WHEN** the current Agent is assembled without tools and the runtime emits no tool activity
- **THEN** the API emits no tool call or tool result events
