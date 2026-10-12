# published-agent-sessions Specification

## Purpose
TBD

## Requirements

### Requirement: Published Agent sessions SHALL be persisted and owner-scoped
The system SHALL persist a Session for each formal published Agent conversation. A Session SHALL belong to the authenticated owner and one Agent. Session list, detail, continuation, and deletion operations SHALL verify ownership and SHALL NOT expose another user's session. Debug execution SHALL NOT create or modify persisted Sessions.

#### Scenario: Create a session on the first published turn
- **WHEN** an authenticated caller starts a published turn without a `session_id`
- **THEN** the system creates a Session owned by that caller for the requested Agent and returns its identifier in turn events

#### Scenario: Continue an owned session
- **WHEN** an authenticated caller submits a published turn for an active Session they own and the Session belongs to the requested Agent
- **THEN** the system accepts the Session for continuation

#### Scenario: Reject another owner's session
- **WHEN** a caller submits a turn or reads a Session owned by another user
- **THEN** the system rejects the operation without revealing the Session contents

#### Scenario: Reject a session for another Agent
- **WHEN** a caller submits a turn using a Session associated with a different Agent
- **THEN** the system rejects the request and does not add a Turn

#### Scenario: Do not persist debug execution
- **WHEN** an authorized user executes an Agent through the debug endpoint
- **THEN** the system emits debug SSE events without creating or modifying persisted Sessions or Turns

### Requirement: Published turns SHALL persist structured query and answer data
Each published user submission SHALL create one Turn with a stable `turn_id`, a per-Session `turn_index`, the selected `agent_id`, the exact `agent_version_id` used, a status, and structured JSON `query` and `answer` values. Query and answer SHALL use a `blocks` array; answer SHALL additionally provide a `tool_calls` array. Text blocks SHALL preserve text, and future supported image/file inputs SHALL be represented as typed blocks with resource references and media metadata. The system SHALL NOT duplicate query text into an `input_text` column or add a JSON schema version field. Turn usage and safe error code/message SHALL be persisted when available.

#### Scenario: Persist a text query and answer
- **WHEN** a published Agent completes a text-only turn
- **THEN** the stored query and answer each contain a text block, the answer contains an empty `tool_calls` array, and the Turn references the published version used

#### Scenario: Preserve ordered multimodal query blocks
- **WHEN** a caller submits supported text together with image or file references
- **THEN** the Turn stores typed blocks in the submitted order, including the text and media references, without flattening them into a duplicated text field

#### Scenario: Persist tool invocation details in answer
- **WHEN** runtime emits tool calls and results during a published turn
- **THEN** the stored answer includes each tool name, structured arguments, result, status, and duration correlated by call ID

#### Scenario: Persist failure with a redacted error
- **WHEN** model, tool, or runtime failure prevents completion
- **THEN** the Turn is marked failed with a stable error code and safe user-facing message, without provider secrets, credentials, or raw sensitive exception details

### Requirement: Published turn history SHALL build subsequent runtime context
When continuing a Session, execution SHALL load that Session's completed Turns in ascending `turn_index` order and include their query and answer content in the runtime context before the current query. Failed and cancelled Turns SHALL remain available in history but SHALL NOT be included as completed conversational context. History loading SHALL enforce the validated `agent_config.context.history_turns` bound (default `10`, platform maximum `50`) from the immutable published Agent spec for the new Turn. Session and turn requests SHALL NOT override this bound.

#### Scenario: Include completed prior turns
- **WHEN** a Session has completed Turns and a new published Turn is started
- **THEN** the runtime context contains completed prior query/answer content in order followed by the current query

#### Scenario: Exclude incomplete prior turns from model context
- **WHEN** the Session contains failed or cancelled Turns
- **THEN** those Turns remain queryable but are excluded from the next runtime context

#### Scenario: Bound history loaded for execution
- **WHEN** the Session contains more completed history than the configured context bound
- **THEN** execution includes only the most recent bounded history while preserving chronological order

#### Scenario: Pin the version used by each turn
- **WHEN** a later published version becomes current after an earlier Turn completed
- **THEN** the earlier Turn retains its original `agent_version_id` and the new Turn records the version selected for its own execution

### Requirement: Session turns SHALL execute sequentially and be idempotent by turn ID
The system SHALL allow at most one running Turn per Session. A request for a Session with a running Turn SHALL be rejected with a stable `session_busy` error. A client-supplied `turn_id` SHALL be used as an idempotency key scoped to the owner and Session; replaying the same completed Turn SHALL NOT execute the Agent again. Turn indices SHALL be positive, strictly increasing within a Session, and unique per Session.

#### Scenario: Reject a second concurrent turn
- **WHEN** a caller submits a new query while the Session already has a running Turn
- **THEN** the system rejects the new request with `session_busy` and does not start another Agent execution

#### Scenario: Reuse an idempotent completed turn
- **WHEN** the caller repeats a request with the same owner, Session, and `turn_id` after that Turn completed
- **THEN** the system does not execute the Agent again and returns or references the existing Turn outcome

#### Scenario: Allocate the next turn index
- **WHEN** a new Turn is accepted for a Session with prior Turns
- **THEN** its `turn_index` is greater than all existing indices and unique for that Session

### Requirement: Published turn lifecycle SHALL persist completion, failure, and cancellation
An accepted published Turn SHALL transition from running to exactly one terminal status: completed, failed, or cancelled. The system SHALL aggregate streamed answer content and usage in memory and persist the result at lifecycle boundaries rather than writing every token delta. Explicit user cancellation or SSE client disconnect SHALL cancel the active runtime operation, persist cancelled status and any partial answer/tool results already collected, and release runtime resources. Debug execution SHALL remain outside this persistence lifecycle.

#### Scenario: Complete a published turn
- **WHEN** the runtime finishes successfully
- **THEN** the system persists the complete answer, tool-call details, final usage and completed timestamp, marks the Turn completed, and emits a terminal completion event

#### Scenario: Cancel a running turn
- **WHEN** the user cancels a published stream while the runtime is active
- **THEN** the system cancels runtime execution, persists the partial answer and cancelled status, and releases turn-scoped resources

#### Scenario: Cancel after client disconnect
- **WHEN** the SSE client disconnects while a published runtime is active
- **THEN** the system cancels runtime execution and persists cancelled status and any collected partial output without requiring delivery of a terminal event

#### Scenario: Persist runtime failure
- **WHEN** an accepted Turn fails because of runtime, model, or tool execution
- **THEN** the system persists failed status, available partial answer/usage, and a stable redacted error code/message

#### Scenario: Do not persist token-level events
- **WHEN** the system streams `message.delta` events to a connected client
- **THEN** it does not write each delta to the database and stores only aggregated turn content and lifecycle data

### Requirement: Session history APIs SHALL support published H5 restoration
The system SHALL provide authenticated APIs to list a caller's Sessions, read a Session with its ordered Turns, and delete an owned Session. Session deletion SHALL make it unavailable to subsequent reads and turn submissions while preserving access isolation. Published H5 SHALL load history from these APIs on entry and render persisted query, answer, and tool-call details after refresh. The UI SHALL disable sending while a Turn is running and SHALL display tool name, arguments, result, and call status when tool-call data is present.

#### Scenario: Restore session history after refresh
- **WHEN** an owner opens a published Agent session after refreshing the page
- **THEN** the UI loads and displays the persisted Turns in `turn_index` order

#### Scenario: List only sessions owned by caller
- **WHEN** an authenticated caller requests the Session list
- **THEN** the response contains only Sessions owned by that caller and supports bounded pagination

#### Scenario: Delete an owned session
- **WHEN** an owner deletes an active Session
- **THEN** it is soft-deleted and no longer appears in list/detail or accepts new turns

#### Scenario: Display tool-call details
- **WHEN** a persisted answer contains tool calls
- **THEN** the UI displays each tool name and provides a readable view of its arguments, result, status, and duration

#### Scenario: Prevent duplicate UI sends
- **WHEN** a Turn is running in the published H5 page
- **THEN** the send control is disabled until the Turn reaches a terminal state
