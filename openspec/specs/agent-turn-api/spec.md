# agent-turn-api Specification

## Purpose
TBD

## Requirements

### Requirement: Agent turn APIs SHALL stream execution events over SSE
The system SHALL provide authenticated `POST /api/v1/agents/{agent_id}/turn/debug` and `POST /api/v1/agents/{agent_id}/turn/stream` endpoints. Both endpoints SHALL use the common execution pipeline and return `text/event-stream`; debug mode MAY include additional redacted diagnostic events while stream mode SHALL expose only public execution events. Debug SHALL execute only the draft spec and SHALL NOT be rejected because of the Agent's `enabled` value or absent `published_version`. Stream SHALL execute only `published/spec.json`, SHALL require `enabled = true` and non-null `published_version`, and SHALL NOT require `status = published` or accept a draft version selector.

#### Scenario: Start a debug turn for a disabled draft
- **WHEN** an authorized caller posts a valid message to debug for an Agent whose `enabled` is false or whose `published_version` is null
- **THEN** the response is an SSE stream driven by the draft spec and common execution pipeline

#### Scenario: Start a normal streaming turn from published spec
- **WHEN** an authorized caller posts a valid message to stream for an Agent with `enabled = true` and non-null `published_version`, including when status is `draft`
- **THEN** the response is an SSE stream driven only by `published/spec.json`

#### Scenario: Reject disabled Agent stream
- **WHEN** an authorized caller starts stream for an Agent whose `enabled` is false
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject stream without published version
- **WHEN** an authorized caller starts stream for an Agent whose `published_version` is null
- **THEN** the system rejects the request before opening the execution event stream

#### Scenario: Reject draft version selector on stream
- **WHEN** a caller requests stream with a version selector for a draft spec
- **THEN** the system rejects the selector or request and never executes `draft/spec.json`

#### Scenario: Reject an unauthorized Agent turn
- **WHEN** a caller cannot manage or execute the requested Agent
- **THEN** the system rejects the request before opening an execution event stream

### Requirement: Published turn execution SHALL establish Session and Turn identities
A published turn request MAY contain a `session_id` and MAY contain a `turn_id`. The system SHALL preserve a supplied Session identifier or generate one before execution when absent, SHALL generate a stable Turn identifier when absent, and SHALL include `session_id` and `turn_id` in every emitted published turn event. The system SHALL NOT expose or generate a separate `run_id`. Debug may use an ephemeral Turn identifier for event correlation but SHALL NOT persist it.

#### Scenario: Generate missing published identities
- **WHEN** a published turn request omits `session_id` and `turn_id`
- **THEN** the system creates the Session and Turn identities, returns both in events, and persists the Turn under the new Session

#### Scenario: Preserve supplied identities
- **WHEN** a published turn request includes valid `session_id` and `turn_id`
- **THEN** every event contains those values and the request is checked for ownership, Agent association, idempotency, and Session availability

#### Scenario: Debug does not create business history
- **WHEN** a debug request has or lacks a session identifier
- **THEN** the system may correlate its transient stream but does not load or write persisted Session/Turn history

### Requirement: Context management SHALL organize messages before Agent invocation
Execution SHALL build an ordered platform message sequence before calling AgentRuntime. Prompt configuration, future history and memory sources, and the current human input SHALL be context inputs and SHALL NOT be Agent construction options. The first implementation SHALL include configured prompt messages and the current human message while leaving history and memory empty.

#### Scenario: Build context with configured prompts
- **WHEN** a spec contains system or developer prompt content and a caller submits a user message
- **THEN** the context manager places the configured prompt messages before the current human message

#### Scenario: Omit empty prompt messages
- **WHEN** one or more configured prompt values are null or blank
- **THEN** the context manager omits those empty messages and still appends the current human message

#### Scenario: Agent construction does not receive prompt
- **WHEN** execution assembles an Agent and later builds a turn context
- **THEN** prompt content is supplied through the AgentRuntime message sequence and is not passed as an Agent Creator construction option

### Requirement: SSE chunks SHALL use a stable event envelope
Every emitted turn event SHALL be encoded as SSE with event type `turn.chunk`. Its JSON data SHALL contain exactly the common routing fields `event_id`, `turn_id`, `session_id`, `event_seq`, `kind`, `data`, and `timestamp`. The SSE `id` SHALL equal `event_id`, and `event_seq` SHALL increase monotonically within one Turn. The envelope SHALL NOT require a `schema_version` field.

#### Scenario: Encode a turn event
- **WHEN** execution emits a normalized event
- **THEN** the API writes `event: turn.chunk`, an `id` matching the JSON `event_id`, and a JSON `data` payload containing the common envelope fields

#### Scenario: Preserve event ordering
- **WHEN** multiple events are emitted during one run
- **THEN** their `event_seq` values are strictly increasing in delivery order

### Requirement: Turn streams SHALL represent AI messages and usage
The public event protocol SHALL support `message.started`, `message.delta`, `message.completed`, and `usage`. AI text and permitted reasoning increments SHALL use delta fields; complete message events SHALL carry the assembled message and finish reason; token usage SHALL be a separate event with input, output, total, optional reasoning token counts, and a final indicator.

#### Scenario: Stream AI text increments
- **WHEN** AgentRuntime produces AI text chunks
- **THEN** the API emits ordered `message.delta` events identifying the AI message and carrying `content_delta`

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

#### Scenario: Do not fabricate tool events
- **WHEN** the current Agent is assembled without tools and the runtime emits no tool activity
- **THEN** the API emits no tool call or tool result events

### Requirement: Turn streams SHALL expose terminal lifecycle events
Each accepted execution SHALL emit `turn.started` before Agent output and exactly one terminal `turn.completed`, `turn.failed`, or `turn.cancelled` outcome when the connection remains writable. The lifecycle payload SHALL identify the business `turn_id`; no separate persisted run entity or `run_id` field SHALL be required. Public failure events SHALL contain a stable error code and redacted message, without a retryability field.

#### Scenario: Complete a run
- **WHEN** AgentRuntime finishes successfully
- **THEN** the stream emits `turn.completed` after final message and usage events

#### Scenario: Fail a run safely
- **WHEN** assembly or runtime execution fails after the SSE stream starts
- **THEN** the stream emits `turn.failed` without credentials, complete prompts, request headers, or unfiltered provider exception text

#### Scenario: Cancel after client disconnect
- **WHEN** the client disconnects while AgentRuntime is still streaming
- **THEN** the system cancels the active runtime operation and releases turn-scoped resources without assuming a cancellation event reached the disconnected client

### Requirement: SSE reconnect and replay SHALL remain unsupported
The first turn streaming implementation SHALL NOT persist turn events, process `Last-Event-ID`, replay partial output, or automatically restart a partially streamed Agent run. Event IDs and sequence numbers SHALL be informational and forward-compatible only.

#### Scenario: Client reconnects after a partial stream
- **WHEN** a client disconnects after receiving some events and submits another turn request
- **THEN** the system creates a new `turn_id` and executes a new turn rather than resuming the old event sequence

#### Scenario: Ignore unsupported replay header
- **WHEN** a request includes `Last-Event-ID`
- **THEN** the system does not claim to replay prior events and does not reuse a prior Turn identity

### Requirement: Debug clients SHALL reuse server-issued session identifiers
Clients integrating the debug turn SHALL treat the server as the sole authority for generating a missing session identifier. A client MAY omit `session_id` on its first request, MUST store a returned value, and MUST reuse that value on subsequent requests without generating one locally.

#### Scenario: Debug client stores server session
- **WHEN** a debug client sends its first request without `session_id` and receives a valid event envelope
- **THEN** it stores the envelope's server-issued `session_id` and includes exactly that value in its next request

#### Scenario: Debug client does not generate session
- **WHEN** a debug client has no stored `session_id`
- **THEN** it does not create a UUID, timestamp, or other locally generated session identifier

### Requirement: Agent stream eligibility must be independent from lifecycle status
The system SHALL decide normal stream eligibility using only Agent visibility, `enabled`, and `published_version` presence; `status = draft` SHALL remain eligible when a previously published version exists and the Agent is enabled.

#### Scenario: Draft with active published version can stream
- **WHEN** an Agent has unsaved draft changes, `status = draft`, `enabled = true`, and a non-null `published_version`
- **THEN** normal stream executes the last published spec and not the changed draft spec
