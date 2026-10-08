## MODIFIED Requirements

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

## ADDED Requirements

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
