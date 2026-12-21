# session-attachments Specification

## Purpose
TBD - created by archiving change add-agent-session-attachments. Update Purpose after archive.
## Requirements
### Requirement: Session attachments SHALL be stored privately with turn-scoped metadata
The system SHALL continue to accept authenticated user uploads as private Session attachments. Model-generated images SHALL NOT be stored as user-upload attachment entries; they SHALL be stored under the private `boagent/images/{asset_id}.{extension}` namespace and recorded in the current Turn `assets` JSON field with safe metadata. Existing uploaded attachment semantics and object key conventions SHALL remain unchanged.

#### Scenario: Keep generated image separate from user uploads
- **WHEN** a scoped image-generation tool produces valid image bytes
- **THEN** the system stores the image under the generated-image namespace and adds metadata to Turn `assets`, without adding it to user-upload `attachments`

#### Scenario: Persist generated asset metadata on a completed Turn
- **WHEN** a turn containing a generated image completes successfully
- **THEN** the Turn `assets` JSON contains the asset ID, source, display metadata, and private object key, while `answer.blocks` contains only the safe image reference

#### Scenario: Reject invalid generated content
- **WHEN** generated content is empty, malformed, unsupported, oversized, or exceeds pixel limits
- **THEN** no accepted asset metadata is added to the Turn and the object is not exposed through history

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
The system SHALL provide authenticated content access for both user-uploaded image attachments and model-generated images. User-uploaded attachments SHALL be served through `/api/v1/agents/{agent_id}/sessions/{session_id}/attachments/{file_id}/content` after resolving attachment metadata through the attachment service and validating owner, Agent, Session, and `published` or `debug` mode scope. For published attachments whose pending metadata has expired, the endpoint SHALL use the retained formal Turn snapshot according to existing Session rules. Generated images SHALL be served through `/api/v1/agents/{agent_id}/sessions/{session_id}/assets/{asset_id}/content` after resolving an asset ID through the owning Turn's Session and Agent scope checks. Both endpoints SHALL stream only validated supported image types and SHALL NOT expose object keys or provider URLs.

#### Scenario: Preview an owned uploaded image attachment
- **WHEN** the owner requests a `file_id` present in an accessible published or debug Session
- **THEN** the matching attachment endpoint validates the scope and streams the private image content with its validated media type

#### Scenario: Preview a published attachment from a retained snapshot
- **WHEN** the pending metadata for an uploaded published image has expired but its attachment metadata is retained in a formal Turn
- **THEN** the published attachment endpoint reads the retained snapshot content after owner, Agent, and Session validation and streams the image

#### Scenario: Preview an owned generated image
- **WHEN** the owner requests an `asset_id` present in an accessible Turn's `assets` metadata
- **THEN** the generated asset endpoint verifies Session ownership and Agent association, then streams the private image

#### Scenario: Reject cross-scope or unknown image resources
- **WHEN** a caller requests an uploaded `file_id` or generated `asset_id` from another owner, Agent, Session, or an unknown resource
- **THEN** the corresponding endpoint returns a non-disclosing not-found or authorization response and does not expose storage details

#### Scenario: Reject unsupported image content
- **WHEN** an attachment or generated asset has a media type outside the supported image types
- **THEN** the endpoint returns a stable not-found response instead of streaming the content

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
