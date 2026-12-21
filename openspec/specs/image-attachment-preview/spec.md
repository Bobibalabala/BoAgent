# image-attachment-preview Specification

## Purpose
TBD - created by archiving change fix-image-attachment-preview. Update Purpose after archive.
## Requirements
### Requirement: 图片附件 SHALL have an authorized content route
The system SHALL provide an authenticated GET endpoint at `/api/v1/agents/{agent_id}/sessions/{session_id}/attachments/{file_id}/content` for image attachments. The endpoint SHALL resolve content through the attachment service after validating the caller's owner, Agent, Session, and `published` or `debug` mode scope. It SHALL stream only supported image media types and SHALL NOT expose object keys, provider URLs, or raw storage errors.

#### Scenario: Load an owned published image attachment
- **WHEN** an owner requests an image `file_id` belonging to an accessible published Session with `mode=published`
- **THEN** the endpoint returns the private image bytes with the validated image media type and inline content disposition

#### Scenario: Load an owned debug image attachment
- **WHEN** an owner requests an image `file_id` belonging to the same Agent and debug Session with `mode=debug`
- **THEN** the endpoint validates the Redis debug session scope and returns the private image bytes

#### Scenario: Reject an attachment outside the caller scope
- **WHEN** a caller requests an attachment from another owner, Agent, Session, or unsupported mode
- **THEN** the endpoint rejects the request with a non-disclosing authorization or not-found response and does not read arbitrary storage content

### Requirement: Formal image attachment previews SHALL recover after sending
The formal H5 conversation and published Session history SHALL render image attachments from persisted attachment metadata by calling the authorized attachment content endpoint with the current Bearer token. The UI SHALL keep text/file attachment display behavior unchanged and SHALL show a stable loading or unavailable state when image content cannot be loaded.

#### Scenario: Show an uploaded image in the formal conversation
- **WHEN** a user sends a message containing an uploaded image and the attachment content request succeeds
- **THEN** the user message displays the returned image instead of only the filename

#### Scenario: Restore an uploaded image in published history
- **WHEN** published history contains an image attachment metadata entry and the user can access its Session
- **THEN** the history view requests the attachment content through the authorized endpoint and displays the image when available

#### Scenario: Handle unavailable formal image content
- **WHEN** the attachment content request fails or the metadata is incomplete
- **THEN** the UI displays a stable unavailable/loading state and does not expose authorization, storage, or provider diagnostics

### Requirement: Debug pending image attachments SHALL have local previews
The Debug composer SHALL display a local preview for each selected image `File` before and during upload. The preview SHALL show the filename, size, upload/error state, and a remove action; non-image attachments SHALL retain their existing compact file-information display. Local preview URLs SHALL be released when the file is removed, replaced, or the component unmounts.

#### Scenario: Preview a selected debug image before upload completes
- **WHEN** a user selects an image in the Debug composer
- **THEN** the composer creates a local object URL and displays a bounded image thumbnail with the filename and upload status

#### Scenario: Remove a pending debug image
- **WHEN** a user removes a pending image attachment
- **THEN** the attachment card disappears, its local object URL is released, and no image preview remains

#### Scenario: Preview upload failure
- **WHEN** a selected image upload fails
- **THEN** the local image preview remains identifiable and the card displays an upload failure state with a remove action

### Requirement: Debug sent image attachments SHALL use authorized content loading
The Debug conversation SHALL render image attachments stored in human messages by loading them through the authorized attachment content endpoint with `mode=debug`. It SHALL keep generated image rendering on the separate generated asset endpoint.

#### Scenario: Show a sent debug image attachment
- **WHEN** a Debug turn contains an uploaded image attachment and the attachment content request succeeds
- **THEN** the human message displays the image loaded from the debug attachment route

#### Scenario: Keep generated asset and uploaded attachment routes separate
- **WHEN** a Debug message contains a generated image asset or an uploaded image attachment
- **THEN** generated images use `/assets/{asset_id}/content` and uploaded images use `/attachments/{file_id}/content`, without guessing resource type from the identifier
