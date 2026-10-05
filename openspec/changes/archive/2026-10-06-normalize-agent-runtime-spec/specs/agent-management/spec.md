## MODIFIED Requirements

### Requirement: Agent edit-state records must be persisted
The system SHALL persist each Agent edit-state record in `boagent_agents` with an `agent_id`, `owner_id`, `name`, optional `description`, `status`, non-null `enabled` boolean-semantic state, optional `model_id`, `model_config` JSON object, `agent_config` JSON object, JSON object `prompt`, `tool_ids` JSON list, `mcp_ids` JSON list, `skill_ids` JSON list, `created_at`, `updated_at`, and optional `deleted_at`.

#### Scenario: Create an empty draft
- **WHEN** an authenticated user creates an Agent without selecting a model
- **THEN** the system persists the record with a new Agent ID, the request user as `owner_id`, empty configuration objects/lists, a normalized prompt object, status `draft`, and `enabled = true`

#### Scenario: Persist configured Agent fields
- **WHEN** a user creates or updates an Agent with model, model parameters, Agent parameters, JSON prompt, and resource ID lists
- **THEN** the system stores those values in their corresponding columns without moving them into another table and retains `description` in the database

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, and disable under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the database-derived canonical Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a spec; enable and disable SHALL update only the database state without deleting or regenerating the spec; soft delete SHALL delete the spec; archive SHALL leave the spec unchanged. Service startup and shutdown SHALL rebuild and remove managed specs respectively.

#### Scenario: Create Agent with JSON prompt
- **WHEN** an authenticated user sends a valid create request containing a JSON `prompt`
- **THEN** the system stores the prompt object, creates a database-derived canonical runtime spec, and returns the edit-state representation including the database description

#### Scenario: Update Agent prompt
- **WHEN** an authorized user sends a valid PATCH request with a JSON `prompt`
- **THEN** the system replaces the stored prompt object, updates `updated_at`, resets status to `draft`, and overwrites the canonical runtime spec

#### Scenario: Duplicate Agent prompt
- **WHEN** an authorized user duplicates an Agent
- **THEN** the new draft copies the source prompt object and other editable configuration, then generates the canonical runtime spec under the new Agent ID
