## MODIFIED Requirements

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
