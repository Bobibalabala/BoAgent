## MODIFIED Requirements

### Requirement: Published turns SHALL persist structured query and answer data
Each published user submission SHALL create one Turn with stable identity, per-Session order, selected Agent/version, status, and structured JSON query/answer. Before SQL persistence, the same turn SHALL be staged in Redis using the same session/turn/message JSON schema as Debug; messages SHALL contain ordered blocks and attachment metadata SHALL belong to its user message/turn. After Redis staging succeeds, SQL SHALL persist the canonical formal Turn. SQL remains authoritative for confirmed formal history; Redis unavailability SHALL prevent turn execution, and SQL commit failure SHALL NOT be reported as a successful persisted turn. Query and answer SHALL use ordered `blocks`; answer SHALL additionally contain `tool_calls`. Text and file/image reference blocks SHALL preserve submitted order. The Turn SHALL have one nullable JSON `attachments` column containing safe attachment metadata for that turn: file ID, filename, validated MIME, byte size, S3 object key and original block index. Reusing a same-session object in a later turn SHALL copy the metadata reference into that Turn JSON without copying the S3 object. File bytes and extracted full text SHALL NOT be stored in query/attachments JSON. The system SHALL NOT create separate attachment asset or attachment-turn-reference SQL tables.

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
- **THEN** the stored answer includes each tool name, structured arguments, result, status, and duration correlated by call ID

#### Scenario: Persist failure with a redacted error
- **WHEN** model, tool, or runtime failure prevents completion
- **THEN** the Turn is marked failed with a stable error code and safe user-facing message, without provider secrets, credentials, or raw sensitive exception details

### Requirement: Published turn history SHALL build subsequent runtime context
When continuing a Session, execution SHALL load completed Turns in ascending `turn_index` order and include their query/answer before the current query. Failed/cancelled turns SHALL remain queryable but SHALL NOT enter completed conversational context. History loading SHALL enforce immutable published `history_turns` (default 10, maximum 50), which requests cannot override. For each included Turn, execution SHALL resolve its attachment JSON entries against private S3 and merge them with query blocks by original block index; turns outside the history window SHALL NOT cause object reads.

#### Scenario: Include completed prior turns
- **WHEN** a Session has completed Turns and a new published Turn starts
- **THEN** runtime contains their query/answer in order followed by the current query

#### Scenario: Exclude incomplete prior turns
- **WHEN** a Session contains failed or cancelled Turns
- **THEN** they remain queryable but are excluded from model context

#### Scenario: Bound attachments to history window
- **WHEN** completed history exceeds configured N
- **THEN** only the most recent N turns' attachment JSON is read in chronological/block order

#### Scenario: Pin version per turn
- **WHEN** the active published version changes later
- **THEN** earlier Turns retain their recorded `agent_version_id`

### Requirement: Session history APIs SHALL support published H5 restoration
Authenticated Session APIs SHALL return ordered query blocks and safe display attachment metadata projected from each Turn.attachments JSON; they SHALL NOT return object keys or permanent URLs. Published H5 SHALL render attachment metadata and load image previews through the authorized content endpoint. Existing owner-scoping, pagination, soft-delete, tool details, and send locking SHALL remain unchanged.

#### Scenario: Restore attachment history after refresh
- **WHEN** an owner reloads a Session with attachment turns
- **THEN** the UI displays each turn's text/file/image blocks and safe attachment metadata, and previews images through the authorized content endpoint

#### Scenario: Do not expose object keys
- **WHEN** Session detail is returned
- **THEN** attachment display data includes file ID/name/MIME/size but no S3 object key or permanent URL
