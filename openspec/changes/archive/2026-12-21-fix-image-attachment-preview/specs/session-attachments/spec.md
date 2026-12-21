## MODIFIED Requirements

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
