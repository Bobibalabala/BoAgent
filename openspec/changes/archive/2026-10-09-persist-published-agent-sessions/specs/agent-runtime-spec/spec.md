## MODIFIED Requirements

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, `version`, and `agent_type`, where `version` is the Agent database status `draft` or `published`, and `agent_type` is copied from the Agent database record without a guessed fallback. `model` SHALL contain the associated model's `model_name` as `primary_model`, plus its `provider`, `model_kind`, `base_url`, existing encrypted API Key as `api_key`, and the Agent's `model_config` as `config`; it SHALL NOT contain the database `model_id` or plaintext credentials. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the Agent database `agent_config` object. The supported `agent_config.context.history_turns` value SHALL be a non-negative integer controlling the maximum number of completed Session Turns injected into runtime context; a missing value SHALL use the platform default and a value above the platform hard limit SHALL be rejected during configuration validation or clamped by the documented publication policy. The value SHALL be part of the immutable published snapshot. `tools`, `mcps`, and `skills` SHALL remain independent top-level arrays and SHALL be empty arrays when no corresponding data exists. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist canonical runtime payload
- **WHEN** a runtime spec is generated from an Agent and its associated model
- **THEN** the JSON object contains only `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills` with the database-derived values, including `agent_info.agent_type`

#### Scenario: Resolve model information from the database relation
- **WHEN** an Agent has a `model_id` referencing an existing model record
- **THEN** `model.primary_model` contains that record's `model_name`, `model.provider` contains its provider, `model.model_kind` contains its model kind, `model.base_url` contains its base URL, and `model.api_key` contains its stored encrypted API Key without writing `model_id`

#### Scenario: Preserve context history configuration
- **WHEN** an Agent has `agent_config.context.history_turns` configured as a non-negative integer within the platform limit
- **THEN** the runtime spec preserves that value and execution uses it as the maximum number of completed historical Turns injected into context

#### Scenario: Apply missing context history default
- **WHEN** an Agent has no `context.history_turns` value
- **THEN** publication and runtime execution use the documented platform default without requiring a client request override

#### Scenario: Reject invalid context history configuration
- **WHEN** an Agent has a negative, non-integer, or over-limit `context.history_turns` value and the configured publication policy rejects over-limit values
- **THEN** validation fails before creating an effective published version and reports a safe configuration error

#### Scenario: Omit management metadata while retaining encrypted credential
- **WHEN** a runtime spec is generated
- **THEN** it contains no description, ownership, enabled state, timestamps, deletion state, database model ID, plaintext credentials, schema version, fallback model, tool-call model, or instruction block fields

#### Scenario: Normalize missing configuration
- **WHEN** an Agent has null or empty prompt, model configuration, Agent configuration, or resource lists
- **THEN** prompt fields use null values, configuration fields use `{}`, `context.history_turns` uses the platform default, and `tools`, `mcps`, and `skills` use `[]`

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id` or its associated Model is unavailable
- **THEN** the system generates the canonical payload with null `primary_model`, `provider`, `model_kind`, `base_url`, and `api_key` fields and does not write a model ID

#### Scenario: Reject or surface missing Agent type
- **WHEN** a runtime spec is generated from an Agent whose `agent_type` is null or blank
- **THEN** generation MUST fail with a configuration error rather than writing a spec with an inferred default Agent type

### Requirement: Published runtime specs must be materialized from supported snapshots
The system SHALL transform the Route A snapshot into the existing runtime spec format. It SHALL resolve model configuration from the model record referenced by snapshot `model_id`, preserve the existing encrypted API key representation in the runtime spec, and SHALL NOT store that credential in the publication snapshot. It SHALL preserve the validated `agent_config.context.history_turns` value in the materialized published spec. Unsupported tool, MCP, and Skill bindings SHALL remain empty runtime arrays in this change.

#### Scenario: Resolve model by snapshot reference
- **WHEN** a published snapshot contains a valid `model_id`
- **THEN** the materializer reads the corresponding model record and constructs the model object required by the existing runtime spec contract

#### Scenario: Preserve published context policy
- **WHEN** a published snapshot contains a valid context history configuration
- **THEN** the materialized published spec contains the same `context.history_turns` value and a published Turn uses that value rather than the current draft value

#### Scenario: Snapshot has no model
- **WHEN** a snapshot contains no `model_id`
- **THEN** materialization follows the existing draft-spec behavior for an Agent without a selected model

#### Scenario: Preserve runtime payload shape
- **WHEN** a draft or published spec is generated from equivalent Agent configuration
- **THEN** both files use the same runtime spec top-level fields and differ only in the supported configuration values represented by the snapshot
