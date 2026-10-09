## MODIFIED Requirements

### Requirement: Agent turn APIs SHALL stream execution events over SSE
The system SHALL provide authenticated `POST /api/v1/agents/{agent_id}/turn/debug` and `POST /api/v1/agents/{agent_id}/turn/stream` endpoints. Both endpoints SHALL return `text/event-stream` and use the common execution pipeline. Debug mode SHALL execute only the draft spec and SHALL NOT create or modify persisted Sessions or Turns. Stream mode SHALL execute only the published spec, SHALL require `enabled = true` and a non-null published version, and SHALL persist the accepted turn under the supplied or generated Session.

#### Scenario: Start a debug turn for a disabled draft
- **WHEN** an authorized caller posts a valid message to debug for an Agent whose `enabled` is false or whose `published_version` is null
- **THEN** the response is an SSE stream driven by the draft spec and no Session or Turn is persisted

#### Scenario: Start a normal published turn
- **WHEN** an authorized caller posts a valid query to stream for an enabled Agent with a published version
- **THEN** the response is an SSE stream driven only by the published spec and a persisted running Turn is created

#### Scenario: Reject disabled Agent stream
- **WHEN** an authorized caller starts stream for an Agent whose `enabled` is false
- **THEN** the system rejects the request before creating a persisted Turn or opening the execution stream

#### Scenario: Reject stream without published version
- **WHEN** an authorized caller starts stream for an Agent whose published version is null
- **THEN** the system rejects the request before creating a persisted Turn or opening the execution stream

#### Scenario: Reject draft version selector on stream
- **WHEN** a caller requests stream with a version selector for a draft spec
- **THEN** the system rejects the selector or request and never executes `draft/spec.json`

#### Scenario: Reject an unauthorized Agent turn
- **WHEN** a caller cannot execute the requested Agent
- **THEN** the system rejects the request before creating a persisted Turn or opening an execution event stream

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

### Requirement: Context management SHALL organize prompt, history, and current query
Execution SHALL build an ordered platform message sequence before calling AgentRuntime. Prompt configuration, bounded completed published Turn history, and the current structured query SHALL be context inputs and SHALL NOT be Agent construction options. The current query SHALL be last. Failed and cancelled historical Turns SHALL not be included in model context.

#### Scenario: Build context with configured prompts and history
- **WHEN** a published Session contains completed Turns and the Agent spec contains prompt content
- **THEN** the context manager places prompt messages first, completed historical query/answer messages in `turn_index` order, and the current query last

#### Scenario: Omit empty prompt messages
- **WHEN** one or more configured prompt values are null or blank
- **THEN** the context manager omits those messages and still includes bounded completed history followed by the current query

#### Scenario: Exclude unfinished history
- **WHEN** a Session contains failed, cancelled, or running Turns
- **THEN** those Turns are not included in the Agent context

#### Scenario: Agent construction does not receive context messages
- **WHEN** execution assembles an Agent and later builds a turn context
- **THEN** prompt, history, and query content are supplied through AgentRuntime invocation messages and not as Agent Creator construction options

### Requirement: SSE chunks SHALL use a stable published Turn event envelope
Every emitted turn event SHALL be encoded as SSE with event type `turn.chunk`. Its JSON data SHALL contain `event_id`, `turn_id`, `session_id`, `event_seq`, `kind`, `data`, and `timestamp`. The SSE `id` SHALL equal `event_id`, and `event_seq` SHALL increase monotonically within one Turn. The envelope SHALL NOT require a `schema_version` field.

#### Scenario: Encode a Turn event
- **WHEN** execution emits a normalized event
- **THEN** the API writes `event: turn.chunk`, an `id` matching the JSON `event_id`, and data containing the published Turn envelope fields

#### Scenario: Preserve event ordering
- **WHEN** multiple events are emitted during one Turn
- **THEN** their `event_seq` values are strictly increasing in delivery order

### Requirement: Turn streams SHALL represent AI messages and usage
The public event protocol SHALL support `message.started`, `message.delta`, `message.completed`, and `usage`. AI text deltas SHALL stream incrementally; `message.completed` SHALL carry the assembled answer content and tool-call details; usage SHALL be a separate event with normalized token counts and a final indicator.

#### Scenario: Stream AI text increments
- **WHEN** AgentRuntime produces AI text chunks
- **THEN** the API emits ordered `message.delta` events identifying the Turn's assistant output and carrying content deltas

#### Scenario: Emit a completed AI message
- **WHEN** an AI response finishes
- **THEN** the API emits `message.completed` containing the complete structured answer blocks, collected tool calls, and finish reason

#### Scenario: Emit final usage
- **WHEN** final model usage becomes available
- **THEN** the API emits a `usage` event containing normalized input, output, total, optional reasoning token counts, and `final = true`

#### Scenario: Limit reasoning visibility
- **WHEN** the runtime produces private reasoning content
- **THEN** published stream mode does not expose private reasoning by default and debug mode only exposes reasoning allowed by its diagnostic policy

### Requirement: Turn streams SHALL represent tool calls and tool results
The public event protocol SHALL define `tool.call.delta`, `tool.call.completed`, and `tool.message` events. Argument deltas SHALL remain fragments until a completed call provides structured arguments. Tool result events SHALL correlate to the originating call and state completion or failure. Published Turn persistence SHALL aggregate these details into `answer.tool_calls` for the UI.

#### Scenario: Stream tool call arguments
- **WHEN** AgentRuntime produces an incremental tool call
- **THEN** the API emits `tool.call.delta` with Turn message ID, tool call ID, index, optional name, and argument delta

#### Scenario: Complete a tool call
- **WHEN** the runtime has the full tool name and arguments
- **THEN** the API emits `tool.call.completed` with the complete structured arguments

#### Scenario: Emit a tool result
- **WHEN** a tool invocation returns or fails
- **THEN** the API emits `tool.message` with message ID, tool call ID, tool name, content, and completed or failed status

#### Scenario: Persist and display a tool call
- **WHEN** a published Turn has tool activity
- **THEN** the persisted answer contains the tool name, arguments, result, status, duration, and call ID, and the published UI can display those details

#### Scenario: Do not fabricate tool events
- **WHEN** the current Agent is assembled without tools and the runtime emits no tool activity
- **THEN** the API emits no tool call or tool result events and persists an empty `tool_calls` array

### Requirement: Turn streams SHALL expose terminal lifecycle events
Each accepted execution SHALL emit `turn.started` before Agent output and exactly one terminal `turn.completed`, `turn.failed`, or `turn.cancelled` outcome when the connection remains writable. The lifecycle payload SHALL identify the business `turn_id`; no separate persisted run entity or `run_id` field SHALL be required. Public failure events SHALL contain a stable error code and redacted message, without a retryability field.

#### Scenario: Complete a published Turn
- **WHEN** AgentRuntime finishes successfully
- **THEN** the stream emits final message and usage events, persists completed status, and emits a terminal `turn.completed` event containing the Turn identity

#### Scenario: Fail a Turn safely
- **WHEN** assembly or runtime execution fails after the SSE stream starts
- **THEN** the stream emits `turn.failed`, persists failed status with a stable redacted error code/message, and includes no credentials, full prompts, request headers, or raw provider exception text

#### Scenario: Cancel after client disconnect
- **WHEN** the client disconnects while AgentRuntime is still streaming
- **THEN** the system cancels the active runtime operation, persists cancelled status and partial collected output, and releases Turn-scoped resources without assuming a cancellation event reached the disconnected client

### Requirement: SSE reconnect and replay SHALL remain unsupported
The first persistent Turn implementation SHALL NOT persist turn events, process `Last-Event-ID`, replay partial output, or automatically restart a partially streamed Agent run. Event IDs and sequence numbers SHALL be informational only; a new request SHALL use a new Turn unless it is an idempotent replay of an existing supplied `turn_id`.

#### Scenario: Client reconnects after a partial stream
- **WHEN** a client disconnects after receiving some events and submits a new Turn request
- **THEN** the system cancels the old runtime and executes a new request rather than resuming the old event sequence

#### Scenario: Ignore unsupported replay header
- **WHEN** a request includes `Last-Event-ID`
- **THEN** the system does not claim to replay prior events or reuse a prior Turn event sequence

### Requirement: Published clients SHALL reuse server-issued Session and Turn identifiers
A published client MAY omit `session_id` and `turn_id` on its first request, SHALL store the values returned in the event envelope, and SHALL reuse them according to the API's continuation and idempotency rules. The client SHALL NOT generate a local Session identifier. Debug clients MAY use their current transient behavior but SHALL not assume debug history is persisted.

#### Scenario: Published client stores server Session
- **WHEN** a published client sends its first request without `session_id` and receives a valid event envelope
- **THEN** it stores the server-issued Session identifier and includes that value in its next request

#### Scenario: Published client stores Turn identity
- **WHEN** a published client starts a new query
- **THEN** it uses the returned Turn identifier to correlate the current stream and does not substitute a separate run identifier

### Requirement: Agent stream eligibility SHALL remain independent from lifecycle status
The system SHALL decide normal stream eligibility using Agent visibility, `enabled`, and `published_version` presence; `status = draft` SHALL remain eligible when a previously published version exists and the Agent is enabled. The selected published version SHALL be recorded on the new Turn.

#### Scenario: Draft with active published version can stream
- **WHEN** an Agent has unsaved draft changes, `status = draft`, `enabled = true`, and a non-null `published_version`
- **THEN** normal stream executes the last published spec, creates a persisted Turn referencing that version, and does not execute the changed draft spec
