## MODIFIED Requirements

### Requirement: Agent publishing APIs must enforce authorization and validation
The system SHALL enforce existing Agent ownership/admin visibility for publication and SHALL validate the required chat model, Agent configuration, and release note before creating a usable published version. When an Agent contains an `image_generation` model role, publication SHALL additionally validate that the referenced model exists, is enabled, is not deleted, has a successful confirmed `image_generation` capability, and has a compatible provider configuration. Publication SHALL not expose credentials or raw secret-bearing configuration.

#### Scenario: Publish without image generation
- **WHEN** an authorized owner publishes an Agent with a valid chat model and no image-generation role
- **THEN** publication succeeds with the legacy chat behavior

#### Scenario: Publish with verified image generation
- **WHEN** an authorized owner publishes an Agent whose image-generation model is enabled and confirmed
- **THEN** publication succeeds and freezes the role reference and safe options in the immutable snapshot

#### Scenario: Reject unavailable image-generation model
- **WHEN** the image-generation model is missing, disabled, deleted, or lacks confirmed capability
- **THEN** publication fails before switching the current version

#### Scenario: Keep credentials out of snapshot
- **WHEN** publication materializes a role-based model snapshot
- **THEN** the snapshot contains references and safe configuration only, never plaintext API keys
