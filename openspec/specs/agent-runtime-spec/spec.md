# agent-runtime-spec Specification

## Purpose
TBD
## Requirements
### Requirement: Agent runtime spec files must be persisted
The system SHALL persist the runtime-loadable configuration of each non-deleted Agent at `AI_DIR/agents/{agent_id}/draft/spec.json`, where `AI_DIR` defaults to `.data` and a relative `AI_DIR` is resolved against the process current working directory. For an Agent with a non-null `published_version`, the system SHALL also persist the runtime configuration for that pointed version at `AI_DIR/agents/{agent_id}/published/spec.json`. Draft specs SHALL be derived from the current Agent edit-state; published specs SHALL be derived from the immutable snapshot identified by `published_version`. Service startup SHALL rebuild draft specs and SHALL reconcile published specs from their pointed snapshots without changing the pointer.

#### Scenario: Create Agent writes draft runtime spec
- **WHEN** an authenticated user creates an Agent
- **THEN** the system writes a UTF-8 JSON draft spec at `AI_DIR/agents/{agent_id}/draft/spec.json`

#### Scenario: Update Agent overwrites only draft spec
- **WHEN** an authorized user updates an Agent with or without a published version
- **THEN** the system overwrites the draft spec from current edit-state and leaves the published spec and pointer unchanged

#### Scenario: Successful publish writes published spec
- **WHEN** an immutable publication record is created and its snapshot is materialized successfully
- **THEN** the system atomically writes `AI_DIR/agents/{agent_id}/published/spec.json` using the same top-level runtime payload structure as the draft spec

#### Scenario: Failed publish preserves previous published spec
- **WHEN** writing a new published spec fails
- **THEN** the system leaves the previous published spec and `published_version` effective and reports publication failure

#### Scenario: Startup reconciles current published spec
- **WHEN** the service starts and an Agent has a valid non-null `published_version`
- **THEN** the system can regenerate the published spec from the pointed immutable snapshot and referenced model configuration

#### Scenario: Relative AI_DIR uses process working directory
- **WHEN** `AI_DIR` is unset or configured as a relative path and the process starts in a working directory
- **THEN** the spec path is resolved from that working directory, using `.data` as the default base directory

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

### Requirement: Runtime spec files must follow Agent availability lifecycle
The system SHALL delete an Agent's draft spec when the Agent is soft-deleted, SHALL leave the spec in place when the Agent is disabled or enabled, and SHALL generate or overwrite all non-deleted Agent specs during service startup. Deleting SHALL be idempotent when the file is already absent. When the service stops, it SHALL delete all Agent draft spec files managed under the configured AI directory.

#### Scenario: Disable Agent preserves spec
- **WHEN** an authorized user disables an Agent successfully
- **THEN** the system updates the database enabled state without deleting or rewriting the Agent draft spec

#### Scenario: Re-enable Agent preserves spec
- **WHEN** an authorized user enables an Agent successfully
- **THEN** the system updates the database enabled state without deleting or rewriting the Agent draft spec

#### Scenario: Soft-delete Agent removes spec
- **WHEN** an authorized user soft-deletes an Agent successfully
- **THEN** the system sets the database Agent disabled and deletes its draft spec

#### Scenario: Missing file removal is harmless
- **WHEN** an authorized user disables or deletes an Agent whose spec file does not exist
- **THEN** the lifecycle operation completes without a file-not-found failure

#### Scenario: Service stop removes managed specs
- **WHEN** the backend service stops after managing Agent runtime specs
- **THEN** the system deletes all draft spec files under the configured AI directory before completing shutdown

#### Scenario: Archive preserves spec
- **WHEN** an authorized user archives an Agent
- **THEN** the system does not delete or rewrite its draft spec as part of this capability

### Requirement: Runtime spec writes must be safe and testable
The system SHALL create missing parent directories, atomically replace an existing canonical spec during writes, and leave no partial target JSON when a write completes or fails before replacement. Atomic writes SHALL preserve the encrypted API Key value exactly as provided by the associated Model record and SHALL NOT create a plaintext temporary representation of the API Key.

#### Scenario: Write creates parent directories
- **WHEN** a canonical spec is generated for an Agent whose draft directory does not exist
- **THEN** the system creates the required directories and writes the canonical JSON successfully

#### Scenario: Rewrite does not expose partial JSON
- **WHEN** an existing canonical spec is overwritten
- **THEN** replacement occurs atomically through a temporary file in the target directory

### Requirement: Runtime spec documents encrypted model credentials
The runtime spec documentation SHALL identify `model.api_key` as an encrypted ciphertext value, state that it MUST NOT be returned as plaintext through an API or log, and state that only a trusted runtime consumer with the configured crypto key may decrypt it for model initialization.

#### Scenario: Documentation distinguishes ciphertext from plaintext
- **WHEN** a developer reads the runtime spec contract
- **THEN** the documentation clearly states that `model.api_key` is encrypted ciphertext and supplies no example containing a plaintext API Key

### Requirement: Published runtime specs must be materialized from supported snapshots
The system SHALL transform the Route A snapshot into the existing runtime spec format. It SHALL resolve model configuration from the model record referenced by snapshot `model_id`, preserve the existing encrypted API key representation in the runtime spec, and SHALL NOT store that credential in the publication snapshot. The publication snapshot SHALL store each MCP binding's self-contained connection configuration with encrypted direct credentials and the binding's original-name `allowed_tools`; it SHALL NOT store plaintext credentials, `auth_ref` reference names, LangChain/FastMCP objects, or a copied MCP tool catalog.

#### Scenario: Resolve model by snapshot reference
- **WHEN** a published snapshot contains a valid `model_id`
- **THEN** the materializer reads the corresponding model record and constructs the model object required by the existing runtime spec contract

#### Scenario: Preserve published context policy
- **WHEN** a published snapshot contains a validated context history configuration
- **THEN** the materialized published spec contains the same `context.history_turns` value and a published Turn uses that value rather than the current draft value

#### Scenario: Snapshot has no model
- **WHEN** a snapshot contains no `model_id`
- **THEN** materialization follows the existing draft-spec behavior for an Agent without a selected model

#### Scenario: Preserve runtime payload shape
- **WHEN** a draft or published spec is generated from equivalent Agent configuration
- **THEN** both files use the same runtime spec top-level fields and differ only in the supported configuration values represented by the snapshot

#### Scenario: Published snapshot freezes self-contained MCP configuration
- **WHEN** a publication record is created for an Agent with MCP bindings
- **THEN** the snapshot stores each binding's reconstructable MCP connection configuration with encrypted direct credentials, namespace, timeout, and original-name allowlist, and does not store plaintext credentials or runtime objects

