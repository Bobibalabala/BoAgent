# agent-publishing-versioning Specification

## Purpose
TBD

## Requirements

### Requirement: Agent publishing must preserve immutable version snapshots
The system SHALL persist every successful Agent publication as an immutable row in `boagent_agent_published` with `version_id`, `agent_id`, per-Agent integer `version`, JSON `snapshot`, `published_by`, and `published_at`. It SHALL enforce uniqueness for `(agent_id, version)`. The Agent edit-state row SHALL contain nullable `published_version` referencing the latest successfully materialized publication's `version_id`. The supported `agent_config.context.history_turns` value SHALL be validated as a non-negative integer, default to `10` when omitted, and be limited to the platform maximum of `50`; the validated value SHALL be included in the immutable snapshot and SHALL NOT be overrideable by a Session or turn request.

#### Scenario: Publish creates the first version
- **WHEN** an authorized owner publishes a valid draft Agent with no prior published records
- **THEN** the system creates version `1`, stores a snapshot of the supported Agent draft configuration including the resolved context history policy, and associates the successful version ID with the Agent

#### Scenario: Version numbers increase per Agent
- **WHEN** an authorized owner publishes an Agent that already has published records
- **THEN** the new immutable record receives one plus the maximum existing version for that Agent, without changing version numbers for other Agents

#### Scenario: Snapshot contains references and supported Agent configuration
- **WHEN** a publication record is created
- **THEN** its snapshot contains the Agent fields needed to regenerate the supported runtime spec, including `model_id`, model parameters, validated `agent_config.context.history_turns`, Agent parameters, Agent type, and prompt, and does not contain model credentials or resolved runtime objects

#### Scenario: Published snapshot defaults omitted history policy
- **WHEN** a draft omits `agent_config.context.history_turns`
- **THEN** publication stores `history_turns = 10` in the snapshot and the published runtime spec uses that value

#### Scenario: Reject invalid history policy
- **WHEN** a draft contains a negative, non-integer, or greater-than-50 `agent_config.context.history_turns`
- **THEN** publication returns a structured validation error and does not switch the effective published version

#### Scenario: Published history policy cannot be request-overridden
- **WHEN** a caller submits a published turn with a Session or request value attempting to change the history turn count
- **THEN** the system ignores or rejects that value and uses the value from the selected immutable published snapshot

#### Scenario: Published record is immutable
- **WHEN** a later edit, rollback, or publication occurs
- **THEN** existing publication rows and their snapshots remain unchanged

### Requirement: Publish must materialize the published runtime spec before switching the current version
The system SHALL expose authenticated `POST /api/v1/agents/{agent_id}/publish`. It SHALL create the published record before generating `AI_DIR/agents/{agent_id}/published/spec.json`, generate the file from the stored snapshot, and preserve the draft spec payload structure. Model details SHALL be resolved by `model_id` when generating the runtime spec. The system SHALL update `boagent_agents.published_version` only after the published spec has been successfully atomically replaced. A file-write failure SHALL leave the previous pointer and published spec effective and SHALL retain the newly created record as an unselected version.

#### Scenario: Successful publication materializes snapshot
- **WHEN** a valid Agent draft is published and spec generation succeeds
- **THEN** the system writes `published/spec.json` in the same payload format as `draft/spec.json`, then points `published_version` to the new record and returns its version details

#### Scenario: Failed materialization does not switch live version
- **WHEN** the publication record is stored but writing `published/spec.json` fails
- **THEN** the API reports publication failure, the prior `published_version` and published spec remain effective, and the new record remains stored without becoming current

#### Scenario: Model credential is not copied into snapshot
- **WHEN** a snapshot referencing a model is materialized as a runtime spec
- **THEN** model configuration is resolved from the model record and no credential value is added to the publication snapshot

#### Scenario: Unsupported resource bindings are out of scope
- **WHEN** an Agent draft has tool, MCP, or Skill bindings during Route A publication
- **THEN** the publication does not claim those bindings are active runtime capabilities and the generated runtime payload retains the currently supported empty resource arrays

### Requirement: Published versions must be queryable and rollback must restore only the draft
The system SHALL expose authenticated version-list and version-detail operations under `/api/v1/agents/{agent_id}/versions`. It SHALL expose `POST /api/v1/agents/{agent_id}/rollback` accepting a `version_id`. Rollback SHALL require that the selected immutable version belongs to the requested Agent, restore its snapshot into the editable Agent record, set status to `draft`, and regenerate `draft/spec.json`; it SHALL NOT change `published_version` or `published/spec.json`.

#### Scenario: List versions in descending order
- **WHEN** an authorized user lists versions for an Agent
- **THEN** the system returns only that Agent's versions ordered by integer version descending without exposing credentials

#### Scenario: Read a version snapshot
- **WHEN** an authorized user requests a version detail belonging to the Agent
- **THEN** the response returns its version metadata and supported configuration snapshot without credentials

#### Scenario: Roll back a version to draft
- **WHEN** an authorized user rolls back to a version belonging to the requested Agent
- **THEN** the system restores the snapshot to editable fields, sets status to `draft`, updates the draft spec, and leaves the current published pointer and published spec unchanged

#### Scenario: Reject a version belonging to another Agent
- **WHEN** a user supplies a version ID that does not belong to the path Agent
- **THEN** the system rejects the request without exposing or copying the other Agent's snapshot

#### Scenario: Re-publish after rollback creates a new version
- **WHEN** a user publishes after restoring an older version to draft
- **THEN** the system creates a new version greater than all prior versions and does not overwrite the historical record

### Requirement: Agent publishing APIs must enforce authorization and validation
The system SHALL enforce existing Agent ownership/admin visibility for publish, version list/detail, and rollback. Publishing SHALL validate required Route A configuration and the referenced model's existence, enabled state, chat capability, and `agent_config.context.history_turns` range before creating a usable published version. API responses and errors SHALL not expose credentials or raw secret-bearing model configuration.

#### Scenario: Non-owner cannot publish or inspect versions
- **WHEN** a non-admin user requests publication or version data for an Agent they do not own
- **THEN** the operation follows existing not-found/authorization behavior and returns no Agent configuration

#### Scenario: Reject invalid publication configuration
- **WHEN** an Agent lacks a supported chat model or has invalid Agent configuration
- **THEN** publication returns structured validation errors and does not change `published_version` or the effective published spec

#### Scenario: Administrator manages another user's versions
- **WHEN** an administrator publishes, lists, reads, or rolls back a non-deleted Agent owned by another user
- **THEN** the operation is allowed subject to the same publication validation and version ownership checks

### Requirement: Agent API documentation must describe publishing and versions
The system SHALL document the `boagent_agent_published` schema, `published_version` reference, publish/version/rollback request and response bodies, validation errors, and the distinct meanings of Agent status and enable state in `docs/modules/agents/tables.md` and `docs/modules/agents/api.md`.

#### Scenario: Read table documentation
- **WHEN** a developer reads the Agent table document
- **THEN** it describes all publication fields, uniqueness, immutable snapshot semantics, and the latest successful version pointer

#### Scenario: Read API documentation
- **WHEN** a developer reads the Agent API document
- **THEN** it documents publish, version list/detail, rollback-to-draft semantics, stream eligibility, and debug eligibility

### Requirement: Agent publishing validates tool availability while preserving immutable snapshots
The system SHALL validate every selected tool before creating a new Agent publication. A selected tool SHALL exist, be enabled, be implementation-available, and pass its runtime configuration validation. The publication SHALL store the resolved tool metadata and configuration in the new immutable snapshot, while existing published snapshots and the current published pointer remain unchanged on validation failure.

#### Scenario: Publish with usable tool binding
- **WHEN** an authorized user publishes an Agent whose selected tools all exist and are enabled and implementation-available
- **THEN** publication succeeds and the new immutable snapshot contains the validated tool configurations

#### Scenario: Reject disabled tool binding
- **WHEN** an authorized user publishes an Agent with a selected tool that an administrator has disabled
- **THEN** publication fails with a stable conflict error and the current published version and published snapshot remain unchanged

#### Scenario: Catalog update does not mutate historical snapshot
- **WHEN** an administrator edits or disables a tool after an Agent has been published
- **THEN** the existing published snapshot remains unchanged and continues to represent the configuration captured at publication time
