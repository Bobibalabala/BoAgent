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
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, `version`, and `agent_type`, where `version` is the Agent database status `draft` or `published`, and `agent_type` is copied from the Agent database record without a guessed fallback. `model` SHALL contain the associated model's `model_name` as `primary_model`, plus its `provider`, `model_kind`, `base_url`, existing encrypted API Key as `api_key`, and the Agent's `model_config` as `config`; it SHALL NOT contain the database `model_id` or plaintext credentials. The `api_key` value SHALL be copied byte-for-byte from `api_key_ciphertext` without decrypting or re-encrypting it. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the normalized Agent database `agent_config` object. The supported `agent_config.context.history_turns` value SHALL be normalized as a non-negative integer, default to `10` when missing, and SHALL NOT exceed the platform hard limit of `50`; values above the limit SHALL be rejected during configuration validation. The value SHALL control the maximum number of completed Session Turns injected into runtime context and SHALL be fixed in the immutable published snapshot. Session and turn requests SHALL NOT override it. `tools` SHALL contain runtime-instantiable snapshots resolved server-side from the Agent's ordered `tool_ids` for draft specs, or copied from the immutable publication snapshot for published specs. Each tool entry SHALL include the fields required by `AgentAssembler` to instantiate the registered builtin or configured HTTP implementation, including identity/type, input schema, parameter definitions, and safe runtime configuration. No plaintext tool authentication secret SHALL be written. `mcps` and `skills` SHALL remain independent top-level arrays and SHALL be empty arrays when no corresponding data exists. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist canonical runtime payload with tool snapshots
- **WHEN** a runtime spec is generated from an Agent and its associated model
- **THEN** the JSON object contains only `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`, and `tools` contains runtime-instantiable snapshots for the Agent's selected tool IDs

#### Scenario: Resolve model information from the database relation
- **WHEN** an Agent has a `model_id` referencing an existing model record
- **THEN** `model.primary_model` contains that record's `model_name`, `model.provider` contains its provider, `model.model_kind` contains its model kind, `model.base_url` contains its base URL, and `model.api_key` contains its stored encrypted API Key without writing `model_id`

#### Scenario: Preserve context history configuration
- **WHEN** an Agent has `agent_config.context.history_turns` configured as a non-negative integer at most `50`
- **THEN** the runtime spec preserves that value and execution uses it as the maximum number of completed historical Turns injected into context

#### Scenario: Apply default context history configuration
- **WHEN** an Agent omits `context.history_turns`
- **THEN** the runtime spec and execution use `history_turns = 10`

#### Scenario: Reject out-of-range context history configuration
- **WHEN** an Agent has a negative, non-integer, or greater-than-50 `context.history_turns` value
- **THEN** configuration validation rejects it before the value can become an effective published runtime spec

#### Scenario: Omit management metadata while retaining encrypted credential
- **WHEN** a runtime spec is generated
- **THEN** it contains no description, ownership, enabled state, timestamps, deletion state, database model ID, plaintext credentials, schema version, fallback model, tool-call model, or instruction block fields

#### Scenario: Normalize missing configuration
- **WHEN** an Agent has null or empty prompt, model configuration, Agent configuration, or resource lists
- **THEN** prompt fields use null values, configuration fields use `{}`, and `tools`, `mcps`, and `skills` use `[]` when their corresponding bindings are empty

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id` or its associated Model is unavailable
- **THEN** the system generates the canonical payload with null `primary_model`, `provider`, `model_kind`, `base_url`, and `api_key` fields and does not write a model ID

#### Scenario: Reject or surface missing Agent type
- **WHEN** a runtime spec is generated from an Agent whose `agent_type` is null or blank
- **THEN** generation MUST fail with a configuration error rather than writing a spec with an inferred default Agent type

#### Scenario: Draft spec resolves IDs to current runtime tool definitions
- **WHEN** an Agent draft is created, updated, or rebuilt during startup with valid `tool_ids`
- **THEN** the system resolves those IDs from the tool catalog and writes corresponding current runtime-instantiable tool snapshots without copying tool definitions into the Agent edit-state record

#### Scenario: Published spec uses immutable tool definitions
- **WHEN** a published spec is materialized or reconciled from its immutable publication snapshot
- **THEN** its tools are taken from that snapshot and do not drift when the tool catalog changes later

#### Scenario: Reject invalid tool before replacing effective spec
- **WHEN** a selected tool ID is duplicate, missing, disabled, deleted, or implementation-unavailable
- **THEN** materialization fails before replacing the effective spec and reports a stable configuration conflict

#### Scenario: Tool secrets remain protected
- **WHEN** a tool configuration contains authentication secrets
- **THEN** generated draft and published specs do not contain plaintext secret values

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
The system SHALL transform the Route A snapshot into the existing runtime spec format. It SHALL resolve model configuration from the model record referenced by snapshot `model_id`, preserve the existing encrypted API key representation in the runtime spec, and SHALL NOT store that credential in the publication snapshot. Unsupported tool, MCP, and Skill bindings SHALL remain empty runtime arrays in this change.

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
