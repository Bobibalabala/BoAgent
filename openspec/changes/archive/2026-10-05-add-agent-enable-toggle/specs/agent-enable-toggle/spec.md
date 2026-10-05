## ADDED Requirements

### Requirement: Agent enable state must be persisted independently from lifecycle status
The system SHALL persist a non-null boolean-semantic `enabled` field for every Agent independently from `status`. New and migrated Agents SHALL default to enabled, and `enabled` SHALL NOT change the meaning or allowed values of `status`.

#### Scenario: New Agent starts enabled
- **WHEN** an authenticated user creates an Agent
- **THEN** the system stores and returns `enabled` as `true` while the lifecycle status remains `draft`

#### Scenario: Existing Agents are migrated
- **WHEN** the database migration adds the enable field to existing Agent records
- **THEN** every non-deleted and deleted existing record receives the enabled value `true`

#### Scenario: Lifecycle and enable state are independent
- **WHEN** an Agent is archived or its editable configuration is updated
- **THEN** the system changes only the applicable lifecycle fields and does not implicitly change `enabled`

### Requirement: Agent enable actions must enforce ownership and persist state
The system SHALL expose authenticated `POST /api/v1/agents/{agent_id}/enable` and `POST /api/v1/agents/{agent_id}/disable` actions. A non-admin SHALL only change an Agent they own; an administrator SHALL be able to change any non-deleted Agent. Each successful action SHALL update `updated_at` and return the complete Agent representation.

#### Scenario: Owner enables an Agent
- **WHEN** an Agent owner calls the enable action for their non-deleted Agent
- **THEN** the system persists `enabled = true` and returns the Agent with `enabled` set to `true`

#### Scenario: Owner disables an Agent
- **WHEN** an Agent owner calls the disable action for their non-deleted Agent
- **THEN** the system persists `enabled = false` and returns the Agent with `enabled` set to `false`

#### Scenario: Administrator changes another user's Agent
- **WHEN** an administrator calls either enable or disable action for another user's non-deleted Agent
- **THEN** the system performs the requested state change

#### Scenario: Non-owner cannot change an Agent
- **WHEN** a non-admin calls either action for an Agent owned by another user
- **THEN** the system returns the existing not-found/authorization behavior and does not change the record

#### Scenario: Deleted Agent cannot be toggled
- **WHEN** a user calls either action for a soft-deleted Agent
- **THEN** the system rejects the request as not found and leaves the deleted record disabled or unchanged

### Requirement: Agent duplication and deletion must handle enable state safely
The system SHALL create duplicated Agents as enabled drafts regardless of the source enable state, and SHALL set `enabled = false` when an Agent is soft-deleted.

#### Scenario: Duplicate a disabled Agent
- **WHEN** an authorized user duplicates an Agent with `enabled = false`
- **THEN** the new Agent is a `draft` with `enabled = true` and copied editable configuration

#### Scenario: Soft delete an enabled Agent
- **WHEN** an authorized user soft-deletes an Agent
- **THEN** the system sets `deleted_at`, sets `enabled = false`, updates `updated_at`, and excludes it from normal visibility

## MODIFIED Requirements

### Requirement: Agent edit-state records must be persisted
The system SHALL persist each Agent edit-state record in `boagent_agents` with an `agent_id`, `owner_id`, `name`, optional `description`, `status`, non-null `enabled` boolean-semantic state, optional `model_id`, `model_config` JSON object, `agent_config` JSON object, optional `system_prompt`, `tool_ids` JSON list, `mcp_ids` JSON list, `skill_ids` JSON list, `created_at`, `updated_at`, and optional `deleted_at`.

#### Scenario: Create an empty draft
- **WHEN** an authenticated user creates an Agent without selecting a model
- **THEN** the system persists the record with a new agent ID, the request user as `owner_id`, empty configuration objects/lists, status `draft`, and `enabled = true`

#### Scenario: Persist configured Agent fields
- **WHEN** a user creates or updates an Agent with model, model parameters, Agent parameters, prompt, and resource ID lists
- **THEN** the system stores those values in their corresponding columns without moving them into another table

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, and disable under `/api/v1/agents`.

#### Scenario: Create Agent
- **WHEN** an authenticated user sends a valid create request
- **THEN** the system creates an enabled draft Agent owned by that user and returns its edit-state representation

#### Scenario: Get Agent detail
- **WHEN** an authorized user requests `GET /api/v1/agents/{agent_id}` for an active Agent
- **THEN** the system returns the complete edit-state configuration including `enabled`

#### Scenario: Update Agent
- **WHEN** an authorized user sends a valid `PATCH /api/v1/agents/{agent_id}` request
- **THEN** the system updates only supplied editable fields, updates `updated_at`, resets status to `draft`, preserves `enabled`, and returns the result

#### Scenario: Soft delete Agent
- **WHEN** an authorized user sends `DELETE /api/v1/agents/{agent_id}`
- **THEN** the system sets `deleted_at`, sets `enabled = false`, updates `updated_at`, and excludes the record from normal detail and list operations

#### Scenario: Archive Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/archive`
- **THEN** the system sets status to `archived`, preserves `enabled`, and updates `updated_at` without physically deleting the record

#### Scenario: Duplicate Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/duplicate`
- **THEN** the system creates a new enabled draft owned by the acting user, appends `-复制版` to the source name, copies the edit-state configuration and ID lists, and returns the new record

#### Scenario: Enable Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/enable`
- **THEN** the system sets `enabled = true`, updates `updated_at`, and returns the complete Agent representation

#### Scenario: Disable Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/disable`
- **THEN** the system sets `enabled = false`, updates `updated_at`, and returns the complete Agent representation
