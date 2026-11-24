# agent-publishing-versioning Specification

## Purpose
TBD
## Requirements
### Requirement: Agent publishing must preserve immutable version snapshots
The system SHALL persist every successful Agent publication as an immutable row in `boagent_agent_published` with `version_id`, `agent_id`, per-Agent integer `version`, JSON `snapshot`, `release_note`, `published_by`, and `published_at`. `release_note` SHALL be nullable and limited to 500 characters; omitted or blank input SHALL be stored as `null`. It SHALL enforce uniqueness for `(agent_id, version)`. The Agent edit-state row SHALL contain nullable `published_version` referencing the latest successfully materialized publication's `version_id`. The supported `agent_config.context.history_turns` value SHALL be validated as a non-negative integer, default to `10` when omitted, and be limited to the platform maximum of `50`; the validated value SHALL be included in the immutable snapshot and SHALL NOT be overrideable by a Session or turn request.

#### Scenario: Publish creates the first version with an optional release note
- **WHEN** an authorized owner publishes a valid draft Agent with no prior published records and supplies a release note
- **THEN** the system creates version `1`, stores the trimmed release note with the snapshot of the supported Agent draft configuration including the resolved context history policy, and associates the successful version ID with the Agent

#### Scenario: Publish without a release note
- **WHEN** an authorized owner publishes a valid draft Agent without a release note or with only whitespace
- **THEN** the system stores `release_note` as `null` and otherwise creates the publication normally

#### Scenario: Version numbers increase per Agent
- **WHEN** an authorized owner publishes an Agent that already has published records
- **THEN** the new immutable record receives one plus the maximum existing version for that Agent, without changing version numbers for other Agents

#### Scenario: Snapshot contains references and supported Agent configuration
- **WHEN** a publication record is created
- **THEN** its snapshot contains the Agent fields needed to regenerate the supported runtime spec, including `model_id`, model parameters, validated `agent_config.context.history_turns`, Agent parameters, Agent type, and prompt, and does not contain the release note, model credentials, or resolved runtime objects

#### Scenario: Reject an overlong release note
- **WHEN** a caller submits a release note longer than 500 characters
- **THEN** publication returns a structured validation error before creating a publication record or changing the effective published version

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
- **THEN** existing publication rows, their release notes, and their snapshots remain unchanged

### Requirement: Publish must materialize the published runtime spec before switching the current version
The system SHALL expose authenticated `POST /api/v1/agents/{agent_id}/publish` as a registered route reachable over HTTP. The route SHALL accept an optional JSON `release_note` string or null. The service SHALL permit publication only when the current Agent status is `draft`; a `published` or `archived` Agent SHALL be rejected before a new publication record is created. It SHALL create the published record before generating `AI_DIR/agents/{agent_id}/published/spec.json`, generate the file from the stored snapshot, and preserve the draft spec payload structure. Model details SHALL be resolved by `model_id` when generating the runtime spec. The system SHALL update `boagent_agents.published_version` only after the published spec has been successfully atomically replaced. A file-write failure SHALL leave the previous pointer and published spec effective and SHALL retain the newly created record as an unselected version.

#### Scenario: Successful publication materializes snapshot
- **WHEN** a valid draft Agent is published with an optional release note and spec generation succeeds
- **THEN** the system writes `published/spec.json` in the same payload format as `draft/spec.json`, stores the release note on the new publication record, points `published_version` to the new record, and returns its version details including the release note

#### Scenario: Reject publication for a published Agent
- **WHEN** an authorized owner submits publish for an Agent whose status is `published`
- **THEN** the API returns a structured conflict error, does not create a version, and leaves the current pointer and published spec unchanged

#### Scenario: Reject publication for an archived Agent
- **WHEN** an authorized owner submits publish for an Agent whose status is `archived`
- **THEN** the API returns a structured conflict error, does not create a version, and leaves the current pointer and published spec unchanged

#### Scenario: Failed materialization does not switch live version
- **WHEN** the publication record is stored but writing `published/spec.json` fails
- **THEN** the API reports publication failure, the prior `published_version` and published spec remain effective, and the new record remains stored without becoming current

#### Scenario: Model credential is not copied into snapshot
- **WHEN** a snapshot referencing a model is materialized as a runtime spec
- **THEN** model configuration is resolved from the model record and no credential value is added to the publication snapshot

#### Scenario: Publish route is HTTP reachable
- **WHEN** an authorized owner submits `POST /api/v1/agents/{agent_id}/publish`
- **THEN** the route is registered with its decorator and the request reaches the publish handler rather than returning a not-found response

### Requirement: Published versions must be queryable and rollback must restore only the draft
The system SHALL expose authenticated version-list and version-detail operations under `/api/v1/agents/{agent_id}/versions`. Version metadata SHALL include the nullable `release_note`. It SHALL expose `POST /api/v1/agents/{agent_id}/rollback` accepting a `version_id`. Rollback SHALL require that the selected immutable version belongs to the requested Agent, restore its snapshot into the editable Agent record including the MCP bindings, set status to `draft`, and regenerate `draft/spec.json`; it SHALL NOT change `published_version`, `published/spec.json`, or the historical release note.

#### Scenario: List versions in descending order with release notes
- **WHEN** an authorized user lists versions for an Agent
- **THEN** the system returns only that Agent's versions ordered by integer version descending, includes each version's release note including null for legacy records, and does not expose credentials

#### Scenario: Read a version snapshot and release note
- **WHEN** an authorized user requests a version detail belonging to the Agent
- **THEN** the response returns its version metadata, nullable release note, and supported configuration snapshot without credentials

#### Scenario: Roll back a version to draft
- **WHEN** an authorized user rolls back to a version belonging to the requested Agent
- **THEN** the system restores the snapshot to editable fields including `mcp_bindings` and `mcp_ids`, sets status to `draft`, regenerates the draft spec with the restored MCP bindings, and leaves the current published pointer and published spec unchanged

#### Scenario: Rollback restores MCP bindings from snapshot
- **WHEN** an authorized user rolls back to a version whose snapshot contains MCP bindings
- **THEN** the restored draft Agent record carries those `mcp_bindings` and derived `mcp_ids`, and the regenerated draft spec contains self-contained MCP connection configuration for those bindings

#### Scenario: Reject a version belonging to another Agent
- **WHEN** a user supplies a version ID that does not belong to the path Agent
- **THEN** the system rejects the request without exposing or copying the other Agent's snapshot or release note

#### Scenario: Re-publish after rollback creates a new version
- **WHEN** a user publishes after restoring an older version to draft
- **THEN** the system creates a new version greater than all prior versions, preserves all prior release notes, and does not overwrite the historical records

### Requirement: Agent publishing APIs must enforce authorization and validation
The system SHALL enforce existing Agent ownership/admin visibility for publication and SHALL validate the required chat model, Agent configuration, and release note before creating a usable published version. When an Agent contains an `image_generation` model role, publication SHALL additionally validate that the referenced model exists, is enabled, is not deleted, has a successful confirmed `image_generation` capability, and has a compatible provider configuration. Publication SHALL not expose credentials or raw secret-bearing configuration.

#### Scenario: Publish without image generation
- **WHEN** an authorized owner publishes an Agent with a valid chat model and no image-generation role
- **THEN** publication succeeds with the legacy chat behavior

#### Scenario: Publish with verified image generation
- **WHEN** an authorized owner publishes an Agent whose image-generation model is enabled and confirmed
- **THEN** publication succeeds and freezes the role reference and safe options in the immutable snapshot

#### Scenario: Reject unavailable image-generation model
- **WHEN** the image-generation model is missing, disabled, deleted, or lacks confirmed capability
- **THEN** publication fails before switching the current version

#### Scenario: Keep credentials out of snapshot
- **WHEN** publication materializes a role-based model snapshot
- **THEN** the snapshot contains references and safe configuration only, never plaintext API keys

### Requirement: Agent API documentation must describe publishing and versions
The system SHALL document the `boagent_agent_published` schema, `published_version` reference, publish/version/rollback request and response bodies, validation errors, and the distinct meanings of Agent status and enable state in `docs/modules/agents/tables.md` and `docs/modules/agents/api.md`.

#### Scenario: Read table documentation
- **WHEN** a developer reads the Agent table document
- **THEN** it describes all publication fields, uniqueness, immutable snapshot semantics, and the latest successful version pointer

#### Scenario: Read API documentation
- **WHEN** a developer reads the Agent API document
- **THEN** it documents publish, version list/detail, rollback-to-draft semantics, stream eligibility, and debug eligibility

### Requirement: Agent publishing validates tool availability while preserving immutable snapshots
The system SHALL validate every selected builtin or HTTP tool before creating a new Agent publication and SHALL additionally validate every selected MCP binding by resolving its MCP ID, checking that the MCP is enabled and not deleted, discovering the current tool names via a live MCP connection, validating the binding wildcard or concrete names against the discovered catalog, and validating every generated `{tool_namespace}_{original_name}` name for uniqueness and supported format. The publication SHALL store the MCP connection configuration, namespace, and binding selection needed for runtime reconstruction without plaintext credentials, `auth_ref` reference names, LangChain/FastMCP objects, or a copied tool catalog. Validation failure SHALL leave the current published version and published spec unchanged.

#### Scenario: Publish with usable tool binding
- **WHEN** an authorized user publishes a draft Agent whose selected tools all exist and are enabled and implementation-available
- **THEN** publication succeeds and the new immutable snapshot contains the validated tool configurations and release note metadata

#### Scenario: Reject disabled tool binding
- **WHEN** an Agent publication contains a selected tool that an administrator has disabled
- **THEN** publication fails with a stable conflict error and the current published version and published snapshot remain unchanged

#### Scenario: Catalog update does not mutate historical snapshot
- **WHEN** an administrator edits or disables a tool after an Agent has been published
- **THEN** the existing published snapshot and release note remain unchanged and continue to represent the configuration captured at publication time

#### Scenario: Publish with usable MCP binding
- **WHEN** an Agent references an enabled MCP and its selected concrete tools or wildcard are valid at live discovery
- **THEN** the immutable snapshot contains the safe reconstructable MCP configuration with encrypted direct credentials and the original-name binding

#### Scenario: Reject stale MCP tool selection at publish
- **WHEN** an Agent publication contains a concrete MCP tool name that live discovery no longer advertises
- **THEN** publication fails with a stable conflict error and leaves the current published version and published spec unchanged

#### Scenario: Reject disabled MCP binding at publish
- **WHEN** an Agent references a disabled or deleted MCP during publication
- **THEN** publication fails with a stable conflict or not-found error and leaves the current published snapshot unchanged

#### Scenario: Reject generated tool-name collision at publish
- **WHEN** two selected MCP bindings would expose the same `{tool_namespace}_{original_name}` tool name
- **THEN** publication fails before switching the current published version

#### Scenario: Reject MCP credential reference form at publish
- **WHEN** an MCP binding's configuration uses a `token_ref` or `api_key_ref` reference form instead of an encrypted direct credential
- **THEN** publication fails with a stable configuration error guiding the user to reconfigure the MCP with a direct encrypted credential

