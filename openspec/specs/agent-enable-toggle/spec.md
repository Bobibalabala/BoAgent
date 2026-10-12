# agent-enable-toggle Specification

## Purpose
TBD

## Requirements

### Requirement: Agent enable state must be persisted independently from lifecycle status
The system SHALL persist a non-null boolean-semantic `enabled` field for every Agent independently from `status`. New and migrated Agents SHALL default to enabled, and `enabled` SHALL NOT change the meaning or allowed values of `status`. The `enabled` field SHALL be enforced for normal published stream execution but SHALL NOT prevent draft debug execution.

#### Scenario: New Agent starts enabled
- **WHEN** an authenticated user creates an Agent
- **THEN** the system stores and returns `enabled` as `true` while the lifecycle status remains `draft`

#### Scenario: Existing Agents are migrated
- **WHEN** the database migration adds the enable field to existing Agent records
- **THEN** every non-deleted and deleted existing record receives the enabled value `true`

#### Scenario: Lifecycle and enable state are independent
- **WHEN** an Agent is archived or its editable configuration is updated
- **THEN** the system changes only the applicable lifecycle fields and does not implicitly change `enabled`

#### Scenario: Disabled Agent cannot use normal stream
- **WHEN** an authorized caller starts normal stream for an Agent whose `enabled` is false
- **THEN** the system rejects the request before executing the published spec

#### Scenario: Disabled Agent can use draft debug
- **WHEN** an authorized caller starts debug for a disabled Agent
- **THEN** the system runs the draft spec without treating `enabled` as a debug restriction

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

#### Scenario: Soft-delete an enabled Agent
- **WHEN** an authorized user soft-deletes an Agent
- **THEN** the system sets `deleted_at`, sets `enabled = false`, updates `updated_at`, and excludes it from normal visibility
