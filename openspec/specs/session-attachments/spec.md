# session-attachments Specification

## Purpose
TBD - created by archiving change add-agent-session-attachments. Update Purpose after archive.
## Requirements
### Requirement: Session attachments SHALL be stored privately with turn-scoped metadata
The system SHALL accept authenticated uploads of UTF-8 TXT, Markdown, CSV, PNG, JPEG, and WebP files associated with one published Session or Redis-backed debug Session. The server SHALL enforce configured size and content limits, determine media type from content rather than trusting the submitted MIME type, generate a file ID, and store the original in a private S3 bucket under `sessions/{session_id}/attachments/{file_id}` for published sessions or `debug-sessions/{session_id}/attachments/{file_id}` for Debug. The system SHALL NOT create attachment asset or attachment-turn-reference database tables. Each accepted published Turn SHALL persist one JSON `attachments` field containing its ordered attachment metadata, including file ID, display filename, validated media type, byte size, object key, and block index. Reuse in a later Turn SHALL copy the safe metadata reference into that Turn without copying the S3 object. Published and Debug session/turn/message state SHALL first use the same Redis JSON schema with a 24-hour TTL; published turns SHALL then be persisted to SQL, while Debug state SHALL remain Redis-only. APIs SHALL NOT expose object keys or permanent storage URLs.

#### Scenario: Upload an allowed text file for a published Session
- **WHEN** an authenticated owner uploads a valid UTF-8 text file within configured limits
- **THEN** the system stores the original in private S3, returns a file ID and safe display metadata, and creates no attachment database row

#### Scenario: Upload an attachment for debug
- **WHEN** an authenticated owner uploads a file with `mode=debug` and no debug session ID
- **THEN** the server creates an owner/Agent-scoped Redis debug session with a TTL, stores pending metadata in Redis, and returns its server-issued session ID

#### Scenario: Persist attachment metadata on a published Turn
- **WHEN** an owner submits an accepted published turn containing attachment blocks
- **THEN** the Turn's JSON `attachments` column contains ordered safe metadata and object keys for those files, while file bytes remain in S3

#### Scenario: Keep debug state out of SQL tables
- **WHEN** an owner creates, continues, or resets a debug conversation
- **THEN** debug session/turn/history state exists only in Redis and no formal Session, Turn, DebugSession, DebugTurn, Attachment, or attachment-reference row is written

#### Scenario: Generate the agreed object key
- **WHEN** the server accepts an upload for session `session_abc` and file ID `file_xyz`
- **THEN** the object key is exactly `sessions/session_abc/attachments/file_xyz` for published mode and `debug-sessions/session_abc/attachments/file_xyz` for debug mode, independent of the client filename

#### Scenario: Reject unsupported or mismatched files
- **WHEN** file content is invalid or its detected type is outside the supported allowlist
- **THEN** the upload is rejected with a safe validation error and no accepted turn metadata is persisted

#### Scenario: Deny access to another owner's attachment
- **WHEN** a caller requests or references an attachment outside their Agent/Session scope
- **THEN** the system rejects access without disclosing whether the S3 object exists

### Requirement: S3 attachment objects SHALL NOT be deleted by application TTL or session lifecycle
The system SHALL NOT register uploaded objects in an application-managed expiry index or run an automatic cleanup worker. Redis TTL SHALL apply only to pending metadata and conversation state, never to S3 object lifetime. Resetting or expiring a Debug session, soft-deleting a published Session, or expiring pending metadata SHALL NOT delete its S3 objects. Object deletion, if required, is an independent operator-managed storage policy.

#### Scenario: Expire pending metadata without deleting the object
- **WHEN** pending Redis metadata expires before an attachment is used
- **THEN** the S3 object remains stored and no cleanup index or worker deletes it

#### Scenario: Reset or expire a Debug session
- **WHEN** a Debug session is reset or its Redis TTL expires
- **THEN** Redis session/history keys are removed or expire, while Debug S3 objects remain untouched

#### Scenario: Soft-delete a published Session
- **WHEN** an owner soft-deletes a published Session
- **THEN** SQL Session/Turn visibility changes without enqueueing or deleting its S3 objects

### Requirement: Attachment content SHALL be served through authorized APIs
The system SHALL provide an authenticated content endpoint that verifies owner, Agent, and published/debug Session scope before reading the private S3 object. The endpoint SHALL return validated image content with safe response headers and SHALL NOT redirect to or reveal a permanent object URL. Turn/session history APIs SHALL return display metadata without object keys.

#### Scenario: Preview an owned image
- **WHEN** the owner requests preview content for an image attached to an accessible published or debug Session
- **THEN** the server authorizes the scope, streams the image with validated MIME and safe cache/security headers, and the frontend can render it

#### Scenario: Reject unauthorized preview
- **WHEN** a caller requests content belonging to another owner or Agent
- **THEN** the endpoint returns a non-disclosing not-found response and does not read the object

### Requirement: Attachment context SHALL follow ordered blocks and history window
The system SHALL persist ordered text/file/image references in turn query blocks. For published turns, attachment metadata SHALL be stored in the new Turn `attachments` JSON field rather than copied into a separate attachment table. For debug turns, ordered blocks and safe attachment metadata SHALL be stored in Redis. Runtime SHALL load only the current query and the most recent N completed prior turns according to Agent configuration. It SHALL validate all references against owner/session/Agent scope, enforce per-file and aggregate limits, and SHALL NOT fetch arbitrary client-provided URLs. Images SHALL be converted to LangChain standard multimodal content blocks; text files SHALL be inserted as bounded text blocks. Unsupported image errors from the configured LangChain integration SHALL become stable safe execution errors.

#### Scenario: Build context for recent turns
- **WHEN** an Agent sets a history window of N turns
- **THEN** runtime loads attachment content only for the current turn and the most recent N completed prior turns in original block order

#### Scenario: Reuse an attachment in a later published Turn
- **WHEN** the user selects an earlier attachment for a new turn
- **THEN** the new Turn stores its own attachment JSON entry referencing the existing S3 object, without uploading/copying the object

#### Scenario: Preserve interleaved block order
- **WHEN** the request contains text, image, then more text blocks
- **THEN** persisted Turn query and LangChain HumanMessage preserve that order

#### Scenario: Exclude out-of-window content
- **WHEN** an attachment is referenced only by a turn older than the history window
- **THEN** runtime does not read or send it to the model, while the file remains stored in S3

#### Scenario: Pass images through LangChain
- **WHEN** a current/windowed query references a valid image
- **THEN** AICore emits a LangChain standard image content block and leaves provider-specific conversion to the configured ChatModel integration

#### Scenario: Normalize unsupported image input
- **WHEN** the configured LangChain integration or model rejects image input
- **THEN** execution returns a stable safe error without leaking provider diagnostics or credentials
