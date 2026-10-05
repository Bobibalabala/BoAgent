## ADDED Requirements

### Requirement: Agent runtime spec files must be persisted
The system SHALL persist the runtime-loadable configuration of each newly created or changed Agent at `AI_DIR/agents/{agent_id}/draft/spec.json`, where `AI_DIR` defaults to `.data` and a relative `AI_DIR` is resolved against the process current working directory. The system SHALL also generate or overwrite specs for all Agents whose `deleted_at` is null during service startup, regardless of `enabled` or `status`.

#### Scenario: Create Agent writes runtime spec
- **WHEN** an authenticated user creates an enabled Agent successfully
- **THEN** the system writes a UTF-8 JSON spec at `AI_DIR/agents/{agent_id}/draft/spec.json` containing the Agent runtime configuration

#### Scenario: Update Agent overwrites runtime spec
- **WHEN** an authorized user updates an Agent successfully
- **THEN** the system overwrites that Agent's existing draft spec with the latest runtime configuration

#### Scenario: Copy Agent writes an independent spec
- **WHEN** an authorized user duplicates an Agent successfully
- **THEN** the system writes a spec under the new Agent ID and does not reuse the source Agent's path

#### Scenario: Relative AI_DIR uses process working directory
- **WHEN** `AI_DIR` is unset or configured as a relative path and the process starts in a working directory
- **THEN** the spec path is resolved from that working directory, using `.data` as the default base directory

#### Scenario: Service startup rebuilds all non-deleted specs
- **WHEN** the backend service starts successfully and the database contains Agents with `deleted_at` set to null
- **THEN** the system generates or overwrites a draft spec for every such Agent, including disabled and archived Agents

#### Scenario: Service startup skips soft-deleted Agents
- **WHEN** the backend service starts and an Agent has a non-null `deleted_at`
- **THEN** the system does not generate a draft spec for that Agent

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, and `version`, where `version` is the Agent database status `draft` or `published`. `model` SHALL contain the associated model's `model_name` as `primary_model`, plus its non-sensitive `provider`, `model_kind`, and the Agent's `model_config` as `config`; it SHALL NOT contain the database `model_id` or credentials. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the Agent database `agent_config` object. `tools`, `mcps`, and `skills` SHALL remain independent top-level arrays and SHALL be empty arrays when no corresponding data exists. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist canonical runtime payload
- **WHEN** a runtime spec is generated from an Agent and its associated model
- **THEN** the JSON object contains only `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills` with the database-derived values

#### Scenario: Resolve model information from the database relation
- **WHEN** an Agent has a `model_id` referencing an existing model record
- **THEN** `model.primary_model` contains that record's `model_name`, `model.provider` contains its provider, and `model.model_kind` contains its model kind without writing `model_id`

#### Scenario: Omit management and sensitive metadata
- **WHEN** a runtime spec is generated
- **THEN** it contains no description, ownership, enabled state, timestamps, deletion state, database model ID, credentials, schema version, fallback model, tool-call model, or instruction block fields

#### Scenario: Normalize missing configuration
- **WHEN** an Agent has null or empty prompt, model configuration, Agent configuration, or resource lists
- **THEN** prompt fields use null values, configuration fields use `{}`, and `tools`, `mcps`, and `skills` use `[]`

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id`
- **THEN** the system generates the canonical payload with null model identity fields and does not write a model ID
### Requirement: Runtime spec files must follow Agent availability lifecycle
The system SHALL delete an Agent's draft spec when the Agent is soft-deleted, SHALL leave the spec in place when the Agent is disabled or enabled, and SHALL generate or overwrite all non-deleted Agent specs during service startup. Deleting SHALL be idempotent when the file is already absent. When the service stops, it SHALL delete all Agent draft spec files managed under the configured AI directory.

#### Scenario: Disable Agent preserves spec
- **WHEN** an authorized user disables an Agent successfully
- **THEN** the system updates the database enabled state without deleting or rewriting the Agent draft spec

#### Scenario: Re-enable Agent preserves existing spec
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
The system SHALL create missing parent directories, atomically replace an existing canonical spec during writes, and leave no partial target JSON when a write completes or fails before replacement.

#### Scenario: Write creates parent directories
- **WHEN** a canonical spec is generated for an Agent whose draft directory does not exist
- **THEN** the system creates the required directories and writes the canonical JSON successfully

#### Scenario: Rewrite does not expose partial JSON
- **WHEN** an existing canonical spec is overwritten
- **THEN** replacement occurs atomically through a temporary file in the target directory
