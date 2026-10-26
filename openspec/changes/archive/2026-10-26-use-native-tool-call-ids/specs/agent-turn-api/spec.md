## MODIFIED Requirements

### Requirement: Turn streams SHALL represent tool calls and tool results
The public event protocol SHALL define `tool.call.delta`, `tool.call.completed`, and `tool.message` events. Argument deltas SHALL remain string fragments until a completed tool call provides a complete argument object. Every emitted tool-call lifecycle event SHALL preserve the originating model `tool_call_id` from LangGraph's native messages/tools stream. The execution adapter and SSE router MUST NOT substitute tool `run_id`, tool name, call order, or pending-card uniqueness for a missing model `tool_call_id`. A lifecycle event without an explicit `tool_call_id` MUST NOT be correlated to a different call. Result events SHALL complete or fail only the call with the same ID. Events SHALL preserve runtime delivery order and monotonically increasing `event_seq`.

#### Scenario: Stream tool call arguments with originating ID
- **WHEN** LangGraph emits a model tool-call chunk with `tool_call_id` and subsequent argument fragments for the same model run and call index
- **THEN** the API emits `tool.call.delta` fragments that all carry the same original `tool_call_id`

#### Scenario: Stream native tool start and result IDs
- **WHEN** LangGraph emits `tool-started`, `tool-finished`, or `tool-error` in the native tools stream
- **THEN** the API forwards the native payload's `tool_call_id` unchanged as the lifecycle correlation ID

#### Scenario: Do not substitute a tool run ID
- **WHEN** a tool execution event has a `run_id` but no explicit originating `tool_call_id`
- **THEN** the API does not expose `run_id` as `tool_call_id` and does not correlate the event to another call

#### Scenario: Keep concurrent same-name calls distinct
- **WHEN** two calls to the same tool are active concurrently and their native lifecycle events arrive independently
- **THEN** each event preserves its own original `tool_call_id`, and each result completes only that ID

#### Scenario: Do not correlate missing IDs by name or order
- **WHEN** a lifecycle event lacks `tool_call_id` while one or more calls with the same tool name are pending
- **THEN** the event does not update or complete any pending call

#### Scenario: Preserve observed event order
- **WHEN** assistant text and multiple tool lifecycle events are emitted during one turn
- **THEN** the server sends them in observed runtime order with strictly increasing `event_seq` values and does not group events by type or tool name