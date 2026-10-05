## MODIFIED Requirements

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, and archive under `/api/v1/agents`, and the Agent web UI SHALL consume these operations through the protected Agent management routes without adding unsupported lifecycle actions.

#### Scenario: Create Agent
- **WHEN** an authenticated user sends a valid create request from the Agent creation UI
- **THEN** the system creates a draft Agent owned by that user, returns its edit-state representation, and the UI navigates to or renders the new draft editor

#### Scenario: Get Agent detail
- **WHEN** an authorized user opens an active Agent in the web UI
- **THEN** the UI requests `GET /api/v1/agents/{agent_id}` and renders the complete edit-state configuration

#### Scenario: Update Agent
- **WHEN** an authorized user saves valid changes from the web editor
- **THEN** the UI sends a `PATCH /api/v1/agents/{agent_id}` request containing only editable fields, and renders the returned result with status `draft`

#### Scenario: Soft delete Agent
- **WHEN** an authorized user confirms deletion in the web UI
- **THEN** the UI sends `DELETE /api/v1/agents/{agent_id}`, explains the soft-delete semantics, and excludes the record from the normal list after success

#### Scenario: Archive Agent
- **WHEN** an authorized user confirms archive in the web UI
- **THEN** the UI sends `POST /api/v1/agents/{agent_id}/archive`, reports success, and excludes the record from the default list after success

#### Scenario: Duplicate Agent
- **WHEN** an authorized user confirms duplication in the web UI
- **THEN** the UI sends `POST /api/v1/agents/{agent_id}/duplicate`, displays the returned new draft whose name includes `-复制版`, and offers immediate editing

## ADDED Requirements

### Requirement: Agent edit-state must persist a selectable behavior type
The Agent edit-state API and storage SHALL persist `agent_type` as either `react` or `planning`, SHALL default it to `react` for new and migrated records, and SHALL copy it when an Agent is duplicated.

#### Scenario: Create Agent with default type
- **WHEN** a client creates an Agent without supplying `agent_type`
- **THEN** the system stores and returns `agent_type` as `react`

#### Scenario: Create Agent with planning type
- **WHEN** a client creates an Agent with `agent_type` set to `planning`
- **THEN** the system stores and returns `planning` while keeping the new Agent in `draft` status

#### Scenario: Invalid Agent type is rejected
- **WHEN** a client supplies an `agent_type` other than `react` or `planning`
- **THEN** the request is rejected with validation failure before persistence

#### Scenario: Duplicate preserves Agent type
- **WHEN** an authorized user duplicates an Agent
- **THEN** the new draft retains the source Agent's `agent_type`

#### Scenario: Editing Agent type resets status
- **WHEN** an authorized user changes `agent_type` on a published Agent
- **THEN** the saved Agent status is reset to `draft`
