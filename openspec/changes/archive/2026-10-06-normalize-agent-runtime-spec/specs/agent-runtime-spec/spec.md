## MODIFIED Requirements

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, `version`, and `agent_type`, where `version` is the Agent database status `draft` or `published`. `model` SHALL contain the associated model's `model_name` as `primary_model`, plus its `provider`, `model_kind`, `base_url`, existing encrypted API Key as `api_key`, and the Agent's `model_config` as `config`; it SHALL NOT contain the database `model_id` or plaintext credentials. The `api_key` value SHALL be copied byte-for-byte from `api_key_ciphertext` without decrypting or re-encrypting it. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the Agent database `agent_config` object. `tools`, `mcps`, and `skills` SHALL remain independent top-level arrays and SHALL be empty arrays when no corresponding data exists. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist canonical runtime payload
- **WHEN** a runtime spec is generated from an Agent and its associated model
- **THEN** the JSON object contains only `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills` with the database-derived values

#### Scenario: Resolve model information from the database relation
- **WHEN** an Agent has a `model_id` referencing an existing model record
- **THEN** `model.primary_model` contains that record's `model_name`, `model.provider` contains its provider, `model.model_kind` contains its model kind, `model.base_url` contains its base URL, and `model.api_key` contains its stored encrypted API Key without writing `model_id`

#### Scenario: Omit management metadata while retaining encrypted credential
- **WHEN** a runtime spec is generated
- **THEN** it contains no description, ownership, enabled state, timestamps, deletion state, database model ID, plaintext credentials, schema version, fallback model, tool-call model, or instruction block fields

#### Scenario: Normalize missing configuration
- **WHEN** an Agent has null or empty prompt, model configuration, Agent configuration, or resource lists
- **THEN** prompt fields use null values, configuration fields use `{}`, and `tools`, `mcps`, and `skills` use `[]`

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id`
- **THEN** the system generates the canonical payload with null model identity fields and does not write a model ID

### Requirement: Runtime spec writes must be safe and testable
The system SHALL create missing parent directories, atomically replace an existing canonical spec during writes, and leave no partial target JSON when a write completes or fails before replacement.

#### Scenario: Write creates parent directories
- **WHEN** a canonical spec is generated for an Agent whose draft directory does not exist
- **THEN** the system creates the required directories and writes the canonical JSON successfully

#### Scenario: Rewrite does not expose partial JSON
- **WHEN** an existing canonical spec is overwritten
- **THEN** replacement occurs atomically through a temporary file in the target directory
