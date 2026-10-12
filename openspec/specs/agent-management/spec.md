# agent-management Specification

## Purpose
TBD

## Requirements

### Requirement: Agent edit-state records must be persisted
The system SHALL persist each Agent edit-state record in `boagent_agents` with an `agent_id`, `owner_id`, `name`, optional `description`, `status`, non-null `enabled` boolean-semantic state, optional `model_id`, `model_config` JSON object, `agent_config` JSON object, JSON object `prompt`, `tool_ids` JSON list, `mcp_ids` JSON list, `skill_ids` JSON list, `created_at`, `updated_at`, and optional `deleted_at`.

#### Scenario: Create an empty draft
- **WHEN** an authenticated user creates an Agent without selecting a model
- **THEN** the system persists the record with a new Agent ID, the request user as `owner_id`, empty configuration objects/lists, a normalized prompt object, status `draft`, and `enabled = true`

#### Scenario: Persist configured Agent fields
- **WHEN** a user creates or updates an Agent with model, model parameters, Agent parameters, JSON prompt, and resource ID lists
- **THEN** the system stores those values in their corresponding columns without moving them into another table and retains `description` in the database
### Requirement: Agent status must follow edit-state lifecycle values
The system SHALL accept only `draft`, `published`, and `archived` as Agent statuses, SHALL create new records as `draft`, and SHALL reset an Agent status to `draft` whenever an editable field is updated.

#### Scenario: New Agent starts as draft
- **WHEN** an Agent is created
- **THEN** its status is `draft` regardless of any client-provided status value

#### Scenario: Editing a published record returns it to draft
- **WHEN** an authorized user updates any editable Agent field
- **THEN** the saved status is `draft`

#### Scenario: Unsupported status is rejected
- **WHEN** a request supplies a status outside `draft`, `published`, or `archived`
- **THEN** the request is rejected with validation failure

### Requirement: Users must be isolated by ownership
The system SHALL restrict a non-admin user to Agents whose `owner_id` equals the authenticated user's ID, and SHALL allow an administrator to view and edit Agents owned by any user.

#### Scenario: Owner reads own Agent
- **WHEN** a non-admin requests a detail or list containing an Agent they own
- **THEN** the system returns the Agent if it is not soft-deleted

#### Scenario: Non-owner cannot access Agent
- **WHEN** a non-admin requests, updates, archives, copies, or deletes an Agent owned by another user
- **THEN** the system denies the operation without returning the Agent's configuration

#### Scenario: Administrator manages any Agent
- **WHEN** an administrator requests or edits an Agent owned by another user
- **THEN** the system performs the operation subject to normal resource and status rules

### Requirement: Agent list must support search, pagination, and default ordering
The system SHALL provide a list operation supporting case-insensitive partial matching on `name` and `description`, page-based pagination, and default ascending ordering by `name` with a stable `agent_id` tie-breaker.

#### Scenario: Search by name or description
- **WHEN** a user supplies a non-empty keyword
- **THEN** the list includes accessible non-deleted Agents whose name or description contains the keyword

#### Scenario: Paginate results
- **WHEN** a user supplies a valid page and page size
- **THEN** the response contains only that page's items and pagination metadata including total count

#### Scenario: Default ordering
- **WHEN** no explicit ordering is supplied
- **THEN** returned items are ordered by name ascending and then agent ID ascending

#### Scenario: Normal list excludes archived and deleted records
- **WHEN** a user requests the default Agent list
- **THEN** the response excludes records with status `archived` or a non-null `deleted_at`

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, disable, publish, published-version list/detail, and rollback-to-draft under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the database-derived canonical Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a draft spec; enable and disable SHALL update only database state; soft delete SHALL delete the Agent's managed specs; archive SHALL leave specs unchanged. Publish SHALL create an immutable publication record and materialize the published spec before switching the current published version pointer. Rollback SHALL restore a selected published snapshot to editable draft fields without changing the current published version. Service startup SHALL rebuild draft specs and reconcile the current published spec from its pointed version when available.

#### Scenario: Create Agent with JSON prompt
- **WHEN** an authenticated user sends a valid create request containing a JSON `prompt`
- **THEN** the system stores the prompt object, creates a database-derived draft runtime spec, and returns the edit-state representation including the database description

#### Scenario: Update Agent prompt
- **WHEN** an authorized user sends a valid PATCH request with a JSON `prompt`
- **THEN** the system replaces the stored prompt object, updates `updated_at`, resets status to `draft`, overwrites the draft runtime spec, and preserves any existing published version and spec

#### Scenario: Duplicate Agent prompt
- **WHEN** an authorized user duplicates an Agent
- **THEN** the new draft copies the source editable prompt and configuration, starts without a published version, and generates a draft runtime spec under the new Agent ID

#### Scenario: Publish Agent
- **WHEN** an authorized owner publishes a valid Agent draft
- **THEN** the system creates an immutable publication record, materializes the published spec, and only then updates the Agent's published version pointer

#### Scenario: Roll back to a published snapshot
- **WHEN** an authorized user rolls back to a version belonging to the Agent
- **THEN** the system restores its supported configuration as a draft and leaves the published version pointer unchanged

#### Scenario: Agent API documentation stays synchronized
- **WHEN** Agent lifecycle API or table fields change
- **THEN** `docs/modules/agents/api.md` and `docs/modules/agents/tables.md` document the corresponding request/response and schema changes
### Requirement: Agent configuration JSON must be validated
The system SHALL validate `model_config` and `agent_config` as JSON objects and `tool_ids`, `mcp_ids`, and `skill_ids` as JSON lists of valid ID strings before persistence.

#### Scenario: Valid configuration is accepted
- **WHEN** a request supplies object-shaped model and Agent configurations and lists of string resource IDs
- **THEN** the request is accepted and persisted in the corresponding JSON columns

#### Scenario: Invalid configuration shape is rejected
- **WHEN** a request supplies a scalar/list for a configuration object or a scalar/object for an ID list
- **THEN** the request is rejected with validation failure before database persistence

### Requirement: Agent database operations must use the shared database infrastructure
The agents module SHALL use `boagent.core.infra.database` BaseRepository, the request UnitOfWork/AsyncSession, and the existing transaction boundary; Agent repositories SHALL NOT commit, rollback, close sessions, or use raw SQL.

#### Scenario: Agent write uses request transaction
- **WHEN** a create, update, archive, duplicate, or soft-delete operation succeeds
- **THEN** the changes are committed by the existing UnitOfWork after the service completes

#### Scenario: Agent repository does not own transaction
- **WHEN** an Agent repository performs a persistence operation
- **THEN** it uses the injected session and does not call commit, rollback, or close

### Requirement: Published state must remain reserved for future release
The agents module SHALL store `published` as a valid status value but SHALL NOT expose a publish endpoint or claim that an edit-state row is an immutable runtime snapshot in this change.

#### Scenario: Publish is not available in this change
- **WHEN** a client calls a publish action under the Agent API
- **THEN** no publish operation is provided by this change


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

### Requirement: Agent management web UI must consume lifecycle operations
The Agent web UI SHALL consume the authenticated Agent list, create, detail, update, duplicate, archive, and soft-delete operations through protected management routes, and SHALL refresh or reconcile list data after successful mutations without exposing unsupported publish, run, share, restore, or execution-history actions.

#### Scenario: Successful lifecycle mutation refreshes list
- **WHEN** a user successfully duplicates, archives, or soft-deletes an Agent from the web UI
- **THEN** the UI refreshes the current list and reflects the server result

#### Scenario: Agent editor exposes structured choices
- **WHEN** a user creates or edits an Agent
- **THEN** the UI selects an available chat model from the public model catalog, exposes typed model and Agent parameter controls, and persists the selected Agent type

### Requirement: Agent edit-state must store its latest successful published record ID
The system SHALL add nullable `published_version` to `boagent_agents`. The field SHALL contain the `version_id` of the latest publication whose published spec was successfully materialized, and SHALL remain unchanged when draft configuration is edited or rolled back.

#### Scenario: New Agent has no published version
- **WHEN** a new Agent is created
- **THEN** its `published_version` is null

#### Scenario: Draft edit preserves the live version pointer
- **WHEN** an Agent with a published version is edited or rolled back to an older snapshot
- **THEN** its `published_version` continues pointing to the previously active publication

#### Scenario: Successful publish updates the pointer
- **WHEN** published spec materialization succeeds
- **THEN** `published_version` points to the newly created publication record ID
