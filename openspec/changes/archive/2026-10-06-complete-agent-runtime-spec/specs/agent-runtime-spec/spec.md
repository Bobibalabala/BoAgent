## MODIFIED Requirements

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, `version`, and `agent_type`, where `version` is the Agent database status `draft` or `published`, and `agent_type` is the Agent database `agent_type` without a guessed fallback. `model` SHALL contain the associated model's `model_name` as `primary_model`, its `provider`, `model_kind`, and `base_url`, the Agent's `model_config` as `config`, and `api_key` containing the associated model's existing encrypted API Key value. The `api_key` value SHALL be ciphertext produced by the configured encryption mechanism; the spec generator MUST NOT decrypt it, persist plaintext credentials, or re-encrypt an already encrypted database value. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the Agent database `agent_config` object. `tools`, `mcps`, and `skills` SHALL remain independent top-level arrays and SHALL be empty arrays when no corresponding data exists. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `model_id`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist Agent type in agent info
- **WHEN** a runtime spec is generated for an Agent with `agent_type` set to `react` or `planning`
- **THEN** `agent_info.agent_type` equals the Agent database value and the generator does not infer or replace it with another type

#### Scenario: Persist complete non-sensitive model connection fields
- **WHEN** an Agent references a Model with `model_name`, `provider`, `model_kind`, and `base_url`
- **THEN** the spec stores those values as `model.primary_model`, `model.provider`, `model.model_kind`, and `model.base_url` without storing `model_id`

#### Scenario: Persist encrypted API Key without decrypting
- **WHEN** the referenced Model has a non-null `api_key_ciphertext`
- **THEN** `model.api_key` equals that existing ciphertext byte-for-byte, and the generated JSON contains no plaintext API Key

#### Scenario: Preserve missing API Key as null
- **WHEN** the referenced Model has no configured API Key
- **THEN** `model.api_key` is present with value `null` and the generator does not invent, decrypt, or serialize an empty secret

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id` or its associated Model is unavailable
- **THEN** the canonical `model` object contains `null` for `primary_model`, `provider`, `model_kind`, `base_url`, and `api_key`, while `config` is `{}` when the Agent model configuration is empty

#### Scenario: Reject or surface missing Agent type
- **WHEN** a runtime spec is generated from an Agent whose `agent_type` is null or blank
- **THEN** generation MUST fail with a configuration error rather than writing a spec with an inferred default Agent type

#### Scenario: Keep sensitive values out of diagnostics
- **WHEN** spec generation succeeds or fails
- **THEN** logs, exception messages, and test diagnostics do not include the complete API Key ciphertext or any decrypted API Key

### Requirement: Runtime spec files must be persisted
The system SHALL persist the runtime-loadable configuration of each newly created or changed Agent at `AI_DIR/agents/{agent_id}/draft/spec.json`, where `AI_DIR` defaults to `.data` and a relative `AI_DIR` is resolved against the process current working directory. The system SHALL also generate or overwrite specs for all Agents whose `deleted_at` is null during service startup, regardless of `enabled` or `status`. Every generated spec SHALL use the canonical payload described by the runtime spec payload requirement, including `agent_info.agent_type`, `model.base_url`, and encrypted `model.api_key`.

#### Scenario: Create Agent writes complete runtime spec
- **WHEN** an authenticated user creates an Agent successfully and its referenced Model is available
- **THEN** the system writes a UTF-8 JSON spec containing the Agent type, model base URL, and encrypted API Key fields at `AI_DIR/agents/{agent_id}/draft/spec.json`

#### Scenario: Update Agent overwrites complete runtime spec
- **WHEN** an authorized user updates an Agent successfully
- **THEN** the system atomically overwrites its draft spec with the latest canonical fields, including the current Agent type and model connection values

#### Scenario: Service startup rebuilds complete specs
- **WHEN** the backend service starts successfully and the database contains a non-deleted Agent
- **THEN** the system regenerates its draft spec using the current Agent and Model records, including the new fields

### Requirement: Runtime spec writes must be safe and testable
The system SHALL create missing parent directories, atomically replace an existing canonical spec during writes, and leave no partial target JSON when a write completes or fails before replacement. Atomic writes SHALL preserve the encrypted API Key value exactly as provided by the associated Model record and SHALL NOT create a plaintext temporary representation of the API Key.

#### Scenario: Atomic write preserves encrypted secret
- **WHEN** a canonical spec containing an encrypted API Key replaces an existing spec
- **THEN** the target is either the previous complete JSON or the new complete JSON, and neither target nor temporary JSON contains a decrypted API Key

## ADDED Requirements

### Requirement: Runtime spec documents encrypted model credentials
The runtime spec documentation SHALL identify `model.api_key` as an encrypted ciphertext value, state that it MUST NOT be returned as plaintext through an API or log, and state that only a trusted runtime consumer with the configured crypto key may decrypt it for model initialization.

#### Scenario: Documentation distinguishes ciphertext from plaintext
- **WHEN** a developer reads the runtime spec contract
- **THEN** the documentation clearly states that `model.api_key` is encrypted ciphertext and supplies no example containing a plaintext API Key
