## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Published runtime specs must be materialized from supported snapshots
The system SHALL transform the Route A snapshot into the existing runtime spec format. It SHALL resolve model configuration from the model record referenced by snapshot `model_id`, preserve the existing encrypted API key representation in the runtime spec, and SHALL NOT store that credential in the publication snapshot. Unsupported tool, MCP, and Skill bindings SHALL remain empty runtime arrays in this change.

#### Scenario: Resolve model by snapshot reference
- **WHEN** a published snapshot contains a valid `model_id`
- **THEN** the materializer reads the corresponding model record and constructs the model object required by the existing runtime spec contract

#### Scenario: Snapshot has no model
- **WHEN** a snapshot contains no `model_id`
- **THEN** materialization follows the existing draft-spec behavior for an Agent without a selected model

#### Scenario: Preserve runtime payload shape
- **WHEN** a draft or published spec is generated from equivalent Agent configuration
- **THEN** both files use the same runtime spec top-level fields and differ only in the supported configuration values represented by the snapshot
