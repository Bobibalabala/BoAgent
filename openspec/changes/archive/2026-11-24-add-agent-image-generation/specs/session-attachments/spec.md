## MODIFIED Requirements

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

### Requirement: Attachment content SHALL be served through authorized APIs
The system SHALL provide authenticated content access for generated images using the owning Turn's Session and Agent scope checks. The endpoint SHALL resolve an asset ID through the Turn `assets` metadata and stream the validated private object without exposing the object key or provider URL.

#### Scenario: Preview an owned generated image
- **WHEN** the owner requests an asset ID present in an accessible Turn
- **THEN** the endpoint verifies Session ownership and Agent association, then streams the private image

#### Scenario: Reject cross-scope generated image access
- **WHEN** a caller requests an asset ID from another owner's Session or another Agent
- **THEN** the endpoint returns a non-disclosing not-found response
