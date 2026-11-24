# agent-image-generation Specification

## Purpose
TBD - created by archiving change add-agent-image-generation. Update Purpose after archive.
## Requirements
### Requirement: Agent SHALL support role-based model configuration
Agent configuration SHALL require independent `chat` and optional `image_generation` model roles under `model_config.models`; each role contains a model reference and role-specific options. The system SHALL reject missing `models.chat`, legacy top-level `model_id`, and flat model parameters.

#### Scenario: Configure chat and image generation roles
- **WHEN** an Agent supplies valid chat and image-generation model IDs
- **THEN** the saved configuration and published snapshot preserve both roles independently

#### Scenario: Preserve legacy chat configuration
- **WHEN** an Agent supplies only legacy `model_id` and `model_config`
- **THEN** the system treats them as the chat role and does not create an image-generation role

#### Scenario: Reject an incompatible role model
- **WHEN** an image-generation role references an embedding model or a model without confirmed image-generation capability
- **THEN** save or publish validation rejects the configuration with a stable capability error

### Requirement: The runtime SHALL auto-assemble a scoped image_generation tool
The execution layer SHALL inject the platform `image_generation` tool only when the selected published snapshot contains an image-generation role. The tool SHALL receive current owner, Agent, Session, Turn, model credential, storage, and attachment context through a scoped factory.

#### Scenario: Assemble without image-generation role
- **WHEN** a published Agent has only a chat model
- **THEN** execution creates no image-generation tool

#### Scenario: Assemble with image-generation role
- **WHEN** a published Agent has a valid image-generation model role and current model state permits use
- **THEN** execution injects one `image_generation` tool with the role's configured model and options

#### Scenario: Prevent credential leakage
- **WHEN** the image-generation tool is described, invoked, or errors
- **THEN** tool schemas, events, persisted answers, and logs contain no API key, provider URL, or raw provider response

### Requirement: Image generation SHALL create a private Turn asset
A successful tool call SHALL validate the image, write it to the private `boagent/images/{asset_id}.{extension}` namespace, append safe metadata to the current Turn `assets` JSON field, and return an `image` block referencing the internal asset ID. The provider URL and base64 payload SHALL NOT be returned to the Agent UI or persisted.

#### Scenario: Store a successful generated image
- **WHEN** the tool receives a valid generated image during a turn
- **THEN** it stores the bytes under the private image namespace, records the asset metadata in the Turn `assets` field, and returns an `image` block with asset ID, name, and MIME type

#### Scenario: Surface generated image over SSE and history
- **WHEN** a turn completes with a generated image
- **THEN** SSE completion data and persisted Turn answer contain the safe image block, and authorized history reads can render it by resolving the asset through the owning Turn

#### Scenario: Reject unauthorized or invalid output
- **WHEN** generation output cannot be validated or the scoped Turn context is invalid
- **THEN** no usable asset reference is emitted and execution returns a stable safe failure

