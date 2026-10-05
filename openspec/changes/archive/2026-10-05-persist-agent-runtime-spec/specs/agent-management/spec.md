## MODIFIED Requirements

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, and disable under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a spec; enable and disable SHALL update only the database state without deleting or regenerating the spec; soft delete SHALL delete the spec; archive SHALL leave the spec unchanged. Service startup and shutdown SHALL rebuild and remove managed specs respectively.

#### Scenario: Create Agent
- **WHEN** an authenticated user sends a valid create request
- **THEN** the system creates an enabled draft Agent owned by that user, persists its runtime spec, and returns its edit-state representation

#### Scenario: Get Agent detail
- **WHEN** an authorized user requests `GET /api/v1/agents/{agent_id}` for an active Agent
- **THEN** the system returns the complete edit-state configuration including `enabled`

#### Scenario: Update Agent
- **WHEN** an authorized user sends a valid `PATCH /api/v1/agents/{agent_id}` request
- **THEN** the system updates only supplied editable fields, updates `updated_at`, resets status to `draft`, preserves `enabled`, and overwrites the runtime spec with the result

#### Scenario: Soft delete Agent
- **WHEN** an authorized user sends `DELETE /api/v1/agents/{agent_id}`
- **THEN** the system sets `deleted_at`, sets `enabled = false`, updates `updated_at`, deletes the runtime spec, and excludes the record from normal detail and list operations

#### Scenario: Archive Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/archive`
- **THEN** the system sets status to `archived`, preserves `enabled`, updates `updated_at`, and leaves the runtime spec unchanged

#### Scenario: Duplicate Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/duplicate`
- **THEN** the system creates a new enabled draft owned by the acting user, appends `-复制版` to the source name, copies the edit-state configuration and ID lists, persists a runtime spec under the new Agent ID, and returns the new record

#### Scenario: Enable Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/enable`
- **THEN** the system sets `enabled = true`, updates `updated_at`, leaves the runtime spec unchanged, and returns the complete Agent representation

#### Scenario: Disable Agent
- **WHEN** an authorized user sends `POST /api/v1/agents/{agent_id}/disable`
- **THEN** the system sets `enabled = false`, updates `updated_at`, leaves the runtime spec unchanged, and returns the complete Agent representation
