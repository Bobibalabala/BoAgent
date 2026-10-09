## MODIFIED Requirements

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

### Requirement: Agent publishing APIs must enforce authorization and validation
The system SHALL enforce existing Agent ownership/admin visibility for publish, version list/detail, and rollback. Publishing SHALL validate required Route A configuration, the referenced model's existence, enabled state, chat capability, and `agent_config.context.history_turns` range before creating a usable published version. API responses and errors SHALL not expose credentials or raw secret-bearing model configuration.

#### Scenario: Non-owner cannot publish or inspect versions
- **WHEN** a non-admin user requests publication or version data for an Agent they do not own
- **THEN** the operation follows existing not-found/authorization behavior and returns no Agent configuration

#### Scenario: Reject invalid publication configuration
- **WHEN** an Agent lacks a supported chat model or has invalid Agent configuration, including an invalid history policy
- **THEN** publication returns structured validation errors and does not change `published_version` or the effective published spec

#### Scenario: Administrator manages another user's versions
- **WHEN** an administrator publishes, lists, reads, or rolls back a non-deleted Agent owned by another user
- **THEN** the operation is allowed subject to the same publication validation and version ownership checks
