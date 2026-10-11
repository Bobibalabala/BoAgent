## MODIFIED Requirements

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
