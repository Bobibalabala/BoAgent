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
Each published user submission SHALL create one Turn with stable identity, per-Session order, selected Agent/version, status, and structured JSON query/answer. Before SQL persistence, the same turn SHALL be staged in Redis using the same session/turn/message JSON schema as Debug; messages SHALL contain ordered blocks, attachment metadata SHALL belong to its user message/turn, and completed assistant tool-call messages SHALL preserve the tool call/result relationship. After Redis staging succeeds, SQL SHALL persist the canonical formal Turn. SQL remains authoritative for confirmed formal history; Redis unavailability SHALL prevent turn execution, and SQL commit failure SHALL NOT be reported as a successful persisted turn. Query and answer SHALL use ordered `blocks`; answer SHALL additionally contain `tool_calls`. Text and file/image reference blocks SHALL preserve submitted order. The Turn SHALL have one nullable JSON `attachments` column containing safe attachment metadata for that turn: file ID, filename, validated MIME, byte size, S3 object key and original block index. Reusing a same-session object in a later turn SHALL copy the metadata reference into that Turn JSON without copying the S3 object. File bytes and extracted full text SHALL NOT be stored in query/attachments JSON. The system SHALL NOT create separate attachment asset or attachment-turn-reference SQL tables.

#### Scenario: Persist a text query and answer
- **WHEN** a published Agent completes a text-only turn
- **THEN** the stored query and answer each contain a text block, attachments is null or empty, answer has an empty `tool_calls` array, and Turn references the published version used

#### Scenario: Persist ordered references and turn attachment metadata
- **WHEN** a caller submits interleaved text/file/image blocks
- **THEN** query.blocks preserves their order and Turn.attachments stores safe metadata in matching block order without file bytes or extracted text

#### Scenario: Reuse an S3 object in a later turn
- **WHEN** the owner selects an attachment already used by an earlier turn in the same Session
- **THEN** the new Turn stores its own attachment metadata entry with the same object key and does not upload or copy the S3 object

#### Scenario: Persist tool invocation details in answer
- **WHEN** runtime emits tool calls and results during a published turn
- **THEN** the stored answer includes each tool name, structured arguments, sanitized result metadata, status, and duration correlated by call ID, including image `asset_id` values returned by image tools

#### Scenario: Preserve structured tool history for continuation
- **WHEN** a completed published Turn contains tool calls and tool results
- **THEN** its persisted answer contains enough structured information to reconstruct assistant tool-call and tool-result messages without provider secrets, raw responses, object keys, or image bytes

#### Scenario: Persist failure with a redacted error
- **WHEN** model, tool, or runtime failure prevents completion
- **THEN** the Turn is marked failed with a stable error code and safe user-facing message, without provider secrets, credentials, or raw sensitive exception details

### Requirement: Published turn history SHALL build subsequent runtime context
When continuing a Session, execution SHALL load completed Turns in ascending `turn_index` order and include their query, structured tool-call/result history, and final answer before the current query. Failed/cancelled turns SHALL remain queryable but SHALL NOT enter completed conversational context. History loading SHALL enforce immutable published `history_turns` (default 10, maximum 50), which requests cannot override. For each included Turn, execution SHALL resolve its attachment JSON entries against private S3 and merge them with query blocks by original block index. Generated image assets SHALL remain metadata-only in historical messages; their image bytes SHALL NOT be read merely to build conversational context. Turns outside the history window SHALL NOT cause attachment or asset object reads.

#### Scenario: Include completed prior turns
- **WHEN** a Session has completed Turns and a new published Turn starts
- **THEN** runtime contains each prior query, structured tool calls/results, final answer, and the current query in chronological order

#### Scenario: Restore generated asset identity
- **WHEN** a prior image tool result contains an `asset_id`
- **THEN** the next runtime context includes that sanitized `asset_id`, filename, MIME type, and tool relationship so the Agent can select it for image editing

#### Scenario: Exclude incomplete prior turns
- **WHEN** a Session contains failed or cancelled Turns
- **THEN** they remain queryable but are excluded from model context

#### Scenario: Bound attachments to history window
- **WHEN** completed history exceeds configured N
- **THEN** only the most recent N Turns' attachment JSON and tool metadata are loaded for context, and the editing tool resolves a requested `asset_id` on demand rather than preloading historical image bytes

#### Scenario: Keep historical image bytes out of context
- **WHEN** a completed prior Turn contains generated image assets
- **THEN** context construction does not read or base64-encode those generated image objects, and only safe metadata is passed to the Agent

#### Scenario: Pin version per turn
- **WHEN** the active published version changes later
- **THEN** earlier Turns retain their recorded `agent_version_id`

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
Authenticated Session APIs SHALL return ordered query blocks and safe display attachment metadata projected from each Turn.attachments JSON; they SHALL NOT return object keys or permanent URLs. Published H5 SHALL render attachment metadata and load image previews through the authorized content endpoint. Existing owner-scoping, pagination, soft-delete, tool details, and send locking SHALL remain unchanged.

#### Scenario: Restore attachment history after refresh
- **WHEN** an owner reloads a Session with attachment turns
- **THEN** the UI displays each turn's text/file/image blocks and safe attachment metadata, and previews images through the authorized content endpoint

#### Scenario: Do not expose object keys
- **WHEN** Session detail is returned
- **THEN** attachment display data includes file ID/name/MIME/size but no S3 object key or permanent URL

### Requirement: Published conversation and Session detail SHALL expose workspace files
The published conversation and active Session detail SHALL list ordinary files from the current Session workspace and SHALL allow owners to preview supported plain-text files (`text/plain`, `text/markdown`, `text/csv`) and supported raster images (`image/png`, `image/jpeg`, `image/webp`) or download other files. The workspace file list and contents SHALL remain filesystem-backed and SHALL NOT be copied into SQL Turn history. User-uploaded message attachments SHALL remain separate from workspace files.

#### Scenario: Refresh files after a published turn
- **WHEN** a published turn creates or modifies workspace files and reaches a terminal state
- **THEN** the conversation workspace view refreshes and displays the current Session files

#### Scenario: Reopen files from Session management
- **WHEN** the owner opens an active published Session detail after navigating away or reloading the page
- **THEN** the detail view lists the same Session workspace files and allows supported preview or download

#### Scenario: Keep workspace data out of SQL history
- **WHEN** a published turn creates or modifies workspace files
- **THEN** the system does not store workspace file contents or duplicate file listings in Session/Turn database records

#### Scenario: Reject workspace access to another owner's Session
- **WHEN** a caller requests a workspace list or file content for a Session they do not own or that has been soft-deleted
- **THEN** the system rejects access without revealing workspace contents or filesystem details

### Requirement: Session management SHALL display stable Session and Turn identifiers
The Session management UI SHALL display each listed Session's `session_id` in a dedicated Session ID column. When a Session is opened, each rendered conversation turn SHALL display its `turn_id` together with the existing turn index and time metadata. The UI SHALL use the identifiers returned by the Session list and detail APIs without deriving or replacing them with display labels.

#### Scenario: Display session ID in the session list
- **WHEN** an authenticated owner opens Session management and the Session list returns an item with `session_id`
- **THEN** the list renders a dedicated Session ID column containing that item's `session_id`

#### Scenario: Display turn ID in session detail
- **WHEN** an owner opens a Session whose detail contains a Turn with `turn_id`
- **THEN** the corresponding conversation turn metadata renders that exact `turn_id` alongside the turn index and start time

#### Scenario: Keep identifiers readable for long values
- **WHEN** a Session or Turn identifier is longer than the available layout width
- **THEN** the UI keeps the table/detail layout usable while retaining the identifier as the rendered value rather than replacing it with a generated short ID
