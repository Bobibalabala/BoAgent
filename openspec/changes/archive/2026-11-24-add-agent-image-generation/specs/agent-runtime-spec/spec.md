## MODIFIED Requirements

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and associated model records and SHALL contain the existing top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `model` SHALL remain the backward-compatible chat model object for legacy consumers, and SHALL additionally carry a normalized role map for configured models, with each role containing only model runtime fields and the Agent's role options. The role map SHALL support `chat` and optional `image_generation`; it SHALL NOT contain database model IDs in the materialized provider object or plaintext credentials. Runtime specs SHALL preserve encrypted credential ciphertext only for trusted runtime consumption, and SHALL not contain management metadata or runtime objects. When an Agent role configuration omits `thinking`, Agent execution SHALL interpret the omission as `ThinkingConfig(enabled=False)`; an explicit `thinking.enabled=true` SHALL remain enabled with its configured effort.

#### Scenario: Persist both model roles
- **WHEN** an Agent has chat and image-generation model roles
- **THEN** the runtime spec contains reconstructable role entries for both models and no plaintext credentials

#### Scenario: Require the role-based model configuration
- **WHEN** an Agent configuration omits `model_config.models.chat` or uses a legacy top-level model field
- **THEN** configuration validation rejects it before runtime spec generation
#### Scenario: Do not materialize an unconfigured role
- **WHEN** an Agent has no image-generation model role
- **THEN** the runtime spec contains no image-generation runtime model and execution does not infer one

#### Scenario: Default Agent thinking is disabled
- **WHEN** an Agent runtime spec omits `model.config.thinking`
- **THEN** execution passes `ThinkingConfig(enabled=False)` to the model builder, so a provider's default thinking behavior does not enable thinking for the Agent

#### Scenario: Preserve explicitly enabled thinking
- **WHEN** an Agent runtime spec contains `model.config.thinking.enabled=true`
- **THEN** execution preserves the enabled state and optional effort when creating the chat model

#### Scenario: Exclude management metadata
- **WHEN** a runtime spec is generated
- **THEN** it contains no owner, enabled, timestamps, deletion state, plaintext credentials, or unresolved ORM/runtime object
