## ADDED Requirements

### Requirement: Agent tool binding list supports remote fuzzy search
The Agent editor SHALL display a scrollable tool list sourced from the authenticated tool catalog. The editor SHALL request the catalog with an optional keyword and pagination parameters, SHALL show the default enabled catalog when the keyword is empty, and SHALL use case-insensitive partial matching over tool name and description when a keyword is supplied. Each item SHALL display its binding state based on the Agent's local `tool_ids` and SHALL expose a checkbox for changing that state.

#### Scenario: Load default tool list
- **WHEN** a user opens the Agent tools section with an empty search keyword
- **THEN** the editor requests the default catalog page and renders returned tools in a scrollable list with their type, description, availability, and binding checkbox state

#### Scenario: Search tools by partial keyword
- **WHEN** a user enters a non-empty keyword
- **THEN** the editor requests matching tools from the server and renders the matching page without changing the Agent's selected IDs

#### Scenario: Clear tool search
- **WHEN** a user clears the keyword
- **THEN** the editor requests the default catalog and restores the default list results

#### Scenario: Bind and unbind locally
- **WHEN** a user checks or unchecks an available tool
- **THEN** the editor adds or removes only that tool ID from local `tool_ids` and marks the Agent dirty without issuing a binding mutation immediately

#### Scenario: Show bound state outside current search page
- **WHEN** a bound tool is not present in the current search results
- **THEN** the editor retains its ID and selected count independently of current result items

### Requirement: Agent tool selector enforces tool availability
The Agent editor SHALL show catalog entries that are enabled and not deleted, including entries whose implementation is unavailable. A tool SHALL be newly bindable only when it is enabled and implementation-available. An already-bound tool that becomes unavailable SHALL remain represented as selected with an explicit unavailable state and SHALL allow unbinding, but SHALL NOT be newly selectable after removal. Disabled or deleted tools SHALL not appear in the selectable catalog. Agent editor records SHALL persist only tool IDs, never full tool definitions.

#### Scenario: Show implementation-unavailable enabled tool
- **WHEN** the catalog contains a non-deleted tool with `enabled=1` and `implementation_available=0`
- **THEN** the list displays the tool and its unavailable implementation state with binding disabled when it is not already bound

#### Scenario: Preserve and remove an unavailable existing binding
- **WHEN** the Agent contains an ID for a tool that is no longer implementation-available
- **THEN** the editor preserves and identifies that binding, permits the user to remove it, and does not silently discard its ID

#### Scenario: Hide disabled and deleted tools
- **WHEN** the catalog contains a disabled or soft-deleted tool
- **THEN** the Agent selector does not return or display it as a candidate

#### Scenario: Persist IDs only
- **WHEN** the user saves Agent tool selections
- **THEN** the Agent create/update request contains the selected `tool_ids` and does not contain tool configuration snapshots

### Requirement: Agent draft and published specs contain runtime-instantiable tool snapshots
When materializing a draft runtime spec, the system SHALL resolve each Agent `tool_id` through the tool catalog and store a runtime snapshot containing all fields required by `AgentAssembler` to instantiate the builtin or HTTP tool. The Agent database edit-state SHALL continue to store only tool IDs. Draft and published snapshots SHALL use a consistent runtime tool shape; published snapshots SHALL remain immutable once published. A snapshot SHALL NOT contain plaintext authentication secrets. Missing, duplicate, disabled, deleted, or implementation-unavailable IDs SHALL not be materialized as executable tools.

#### Scenario: Save Agent with a builtin tool
- **WHEN** an Agent with a valid enabled implementation-available builtin tool is created or updated
- **THEN** its edit-state stores only the builtin `tool_id` and its draft spec contains the builtin runtime snapshot needed for registry-based instantiation

#### Scenario: Save Agent with an HTTP tool
- **WHEN** an Agent with a valid enabled implementation-available HTTP tool is created or updated
- **THEN** its edit-state stores only the HTTP `tool_id` and its draft spec contains the schema, parameters, and safe runtime configuration required by the HTTP assembler

#### Scenario: Runtime assembler instantiates spec tools
- **WHEN** the execution assembler receives a valid generated draft or published spec
- **THEN** it instantiates the tools described in the spec and passes them to the Agent creator

#### Scenario: Reject invalid tool binding during materialization
- **WHEN** a bound ID is duplicated, missing, disabled, deleted, or implementation-unavailable
- **THEN** the system rejects the save or publication before replacing the effective runtime spec and reports a stable error

#### Scenario: Keep secrets out of spec snapshots
- **WHEN** a tool configuration contains authentication secrets
- **THEN** the runtime spec contains no plaintext secret values and runtime execution uses only supported safe configuration or references

#### Scenario: Preserve published tool snapshot
- **WHEN** a bound tool's catalog configuration changes after an Agent publication
- **THEN** the existing published spec continues to use its immutable tool snapshot while a newly saved draft may use the current catalog configuration
