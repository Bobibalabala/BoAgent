# debug-attachment-history Specification

## Purpose
TBD - created by archiving change add-agent-session-attachments. Update Purpose after archive.

## Requirements
### Requirement: Debug sessions and turns SHALL be Redis-only and isolated
The system SHALL keep draft debug session identity, completed turn history, and query/answer messages only in Redis using the same session/turn/message JSON schema as published sessions, under owner- and Agent-scoped keys with a 24-hour TTL refreshed by accepted debug activity. Each message SHALL include ordered blocks; attachment metadata SHALL belong to the originating user message/turn, not an unassigned session-level pending list; completed assistant tool-call messages SHALL preserve the tool call/result relationship and sanitized image asset metadata. It SHALL NOT write debug Session, Turn, DebugSession, DebugTurn, Attachment, or attachment-reference rows to SQL. The server SHALL issue debug session IDs. A debug turn SHALL reuse a caller's unexpired session only after validating owner and Agent; otherwise it SHALL create a new session when no ID is supplied or reject an invalid ID. History context SHALL contain only the most recent N completed turns according to the current draft spec's validated `history_turns` value. Redis values SHALL use JSON/schema validation rather than pickle for user-controlled debug data. Generated image bytes SHALL NOT be copied into historical message JSON; only safe asset metadata may be included.

#### Scenario: Create first debug session in Redis
- **WHEN** an authorized user starts debugging without a debug session ID
- **THEN** the server creates a Redis debug session, returns its ID, and writes no SQL session or turn rows

#### Scenario: Continue owned debug session
- **WHEN** the owner submits a debug turn with an unexpired debug session ID belonging to the same Agent
- **THEN** the turn and its attachment metadata are appended to that Redis session and remain absent from formal Session APIs

#### Scenario: Reject another owner's debug session
- **WHEN** a caller submits a debug session ID belonging to another owner or Agent
- **THEN** the system rejects access without returning its history

#### Scenario: Bound debug history
- **WHEN** the Redis debug session has more completed turns than the draft Agent's history window
- **THEN** runtime loads only the most recent N completed turns, their attachment references, and their sanitized tool-call/result metadata in order; the editing tool resolves a requested `asset_id` on demand without preloading image bytes

#### Scenario: Restore generated asset identity in Debug
- **WHEN** a completed Debug turn contains an image tool result with an `asset_id`
- **THEN** the next Debug runtime context includes that sanitized asset identity and tool relationship without loading image bytes into historical messages

#### Scenario: Reset or expire debug session
- **WHEN** the user resets the session or its TTL expires
- **THEN** Redis session/history keys are removed or expire; S3 objects remain untouched and are not queued for cleanup

### Requirement: Debug attachments SHALL be reusable within their Redis session
A pending uploaded debug attachment MAY be temporarily represented in Redis metadata scoped to owner, Agent, and debug session. After turn submission the ordered reference SHALL be stored in that Redis user message/turn; later turns within the same debug session MAY reference the same file ID. Debug attachment references SHALL NOT be available from formal sessions or another debug session. The source object SHALL remain private in S3, use `debug-sessions/{debug_session_id}/attachments/{file_id}`, and SHALL NOT be registered for automatic deletion.

#### Scenario: Reuse debug attachment across turns
- **WHEN** a later debug turn references a file uploaded to the same debug session
- **THEN** the system reuses its S3 object and includes it only if its originating/reference turn is inside the current history window

#### Scenario: Reject debug attachment from another session
- **WHEN** a debug turn references an attachment whose Redis metadata is scoped to a different debug session
- **THEN** the request is rejected and the S3 object is not read

#### Scenario: Keep debug state out of published history
- **WHEN** a user lists or reads formal published sessions
- **THEN** no Redis debug session, turn, attachment metadata, or debug tool-call history is returned
