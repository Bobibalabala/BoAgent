## ADDED Requirements

### Requirement: Tool catalog supports only builtin and HTTP tool types
The system SHALL persist a unified tool catalog in which `tool_type` is exactly `builtin` or `http`, `tool_id` is the stable primary identity, and `name` is globally unique.

#### Scenario: Create a builtin catalog record
- **WHEN** the startup synchronizer discovers a registered builtin tool with a new `tool_id`
- **THEN** the system SHALL create one catalog record with `tool_type` set to `builtin`, the tool metadata, and the generated input schema

#### Scenario: Reject an unsupported tool type
- **WHEN** a tool record or custom tool request uses a `tool_type` other than `builtin` or `http`
- **THEN** the system SHALL reject it before persistence or runtime assembly

#### Scenario: Reject a duplicate tool name
- **WHEN** a new or updated tool would use a `name` already used by another active catalog record
- **THEN** the system SHALL reject the operation with a stable conflict error

### Requirement: Builtin tools have immutable code-defined identifiers
Each builtin tool SHALL define a non-empty fixed `tool_id` in code, and database updates SHALL NOT allow changing its `tool_id` or changing its `tool_type` away from `builtin`.

#### Scenario: Synchronize a builtin identifier
- **WHEN** a registered builtin class has `tool_id` `tool.time.get_current_time`
- **THEN** the catalog SHALL use exactly that value as its `tool_id`

#### Scenario: Attempt to mutate builtin identity
- **WHEN** an update attempts to change the `tool_id` or `tool_type` of an existing builtin record
- **THEN** the system SHALL reject the update and preserve the original identity

### Requirement: Builtin registry is explicit and validated
The system SHALL expose an explicit builtin tool class registration entry point and SHALL build an in-memory `tool_id` to tool-class mapping only after validating every registered class.

#### Scenario: Register a valid builtin class
- **WHEN** the explicit registration entry contains a valid `BaseAgentTool` class with a unique fixed `tool_id`
- **THEN** the registry SHALL expose that class by its `tool_id`

#### Scenario: Detect duplicate builtin identifiers
- **WHEN** two registered builtin classes use the same `tool_id`
- **THEN** registry construction SHALL fail before the application becomes ready

### Requirement: Startup synchronizes builtin metadata incrementally
The system SHALL synchronize builtin `name`, `description`, `input_schema`, implementation availability, and version metadata by `tool_id`, updating only fields whose normalized values changed and SHALL NOT delete missing historical builtin records.

#### Scenario: Insert a newly discovered builtin
- **WHEN** a valid registered builtin has no matching database record
- **THEN** the synchronizer SHALL insert its current metadata and mark its implementation available

#### Scenario: Update changed builtin metadata
- **WHEN** a matching builtin record has a different normalized name, description, or input schema
- **THEN** the synchronizer SHALL update only the changed metadata fields and advance the record version

#### Scenario: Preserve an obsolete builtin record
- **WHEN** a database builtin record has no matching class in the current explicit registry
- **THEN** the synchronizer SHALL preserve the record and mark it unavailable for new binding rather than deleting it

### Requirement: Custom HTTP tools persist validated request configuration
The system SHALL allow authorized users to create and update `http` tool records containing a URL, supported HTTP method, parameter definitions, parameter mapping, response policy, timeout limits, and credential references without persisting plaintext secrets.

#### Scenario: Create a valid HTTP tool
- **WHEN** a user submits a valid unique name, description, input definition, URL, method, and request configuration
- **THEN** the system SHALL validate and persist one `http` catalog record with a generated immutable `tool_id` and normalized input schema

#### Scenario: Reject an unsafe input definition
- **WHEN** a custom tool contains an invalid Python identifier, Python keyword, unsupported type, missing description, or undeclared extra-property allowance
- **THEN** the system SHALL reject the request before persistence

#### Scenario: Store credential references only
- **WHEN** a custom HTTP tool requires authentication
- **THEN** the catalog SHALL store only a credential reference or encrypted representation and SHALL NOT store plaintext secret values in tool metadata
