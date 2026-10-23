# agent-tool-binding Specification

## Purpose
TBD
## Requirements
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
When materializing a draft runtime spec, the system SHALL resolve each Agent `tool_id` through the tool catalog and store a runtime snapshot containing all fields required by `AgentAssembler` to instantiate the builtin or HTTP tool, and SHALL resolve each MCP binding through `boagent_mcps` and store a self-contained MCP connection configuration item in the `mcps` array carrying the transport, `tool_namespace`, transport-specific connection fields, encrypted direct credentials, timeout, and the binding's `allowed_tools`. The Agent database edit-state SHALL continue to store only tool IDs and MCP binding objects. Draft and published snapshots SHALL use a consistent runtime tool and MCP shape; published snapshots SHALL remain immutable once published. A snapshot SHALL NOT contain plaintext authentication secrets or `auth_ref` reference-name fields. Missing, duplicate, disabled, deleted, or implementation-unavailable tool IDs SHALL not be materialized as executable tools. MCP bindings referencing a missing, disabled, or deleted MCP SHALL not be materialized.

#### Scenario: Save Agent with a builtin tool
- **WHEN** an Agent with a valid enabled implementation-available builtin tool is created or updated
- **THEN** its edit-state stores only the builtin `tool_id` and its draft spec contains the builtin runtime snapshot needed for registry-based instantiation

#### Scenario: Save Agent with an HTTP tool
- **WHEN** an Agent with a valid enabled implementation-available HTTP tool is created or updated
- **THEN** its edit-state stores only the HTTP `tool_id` and its draft spec contains the schema, parameters, and safe runtime configuration required by the HTTP assembler

#### Scenario: Save Agent with an MCP binding
- **WHEN** an Agent with a valid enabled non-deleted MCP binding is created or updated
- **THEN** its edit-state stores only the binding object and its draft spec `mcps` array contains a self-contained MCP connection configuration item resolved from `boagent_mcps`, with encrypted direct credentials and the binding's original-name `allowed_tools`

#### Scenario: Runtime assembler instantiates spec tools and MCP runtimes
- **WHEN** the execution assembler receives a valid generated draft or published spec
- **THEN** it instantiates the tools described in the spec and reconstructs MCP runtimes from the spec's self-contained MCP configuration without querying business ORM records

#### Scenario: Reject invalid tool binding during materialization
- **WHEN** a bound tool ID is duplicated, missing, disabled, deleted, or implementation-unavailable
- **THEN** the system rejects the save or publication before replacing the effective runtime spec and reports a stable error

#### Scenario: Reject invalid MCP binding during materialization
- **WHEN** a bound MCP is missing, disabled, or deleted at save time
- **THEN** the system rejects the save before replacing the effective draft spec and reports a stable error

#### Scenario: Keep secrets out of spec snapshots
- **WHEN** a tool or MCP configuration contains authentication secrets
- **THEN** the runtime spec contains no plaintext secret values and no `auth_ref` reference-name fields, and runtime execution uses only supported safe configuration or encrypted direct credentials

#### Scenario: Preserve published tool and MCP snapshots
- **WHEN** a bound tool's or MCP's catalog configuration changes after an Agent publication
- **THEN** the existing published spec continues to use its immutable tool and MCP snapshots while a newly saved draft may use the current catalog configuration

### Requirement: Agent edit-state records must be persisted
The system SHALL persist each Agent edit-state record in `boagent_agents` with an `agent_id`, `owner_id`, `name`, optional `description`, `status`, non-null `enabled` boolean-semantic state, optional `model_id`, `model_config` JSON object, `agent_config` JSON object, JSON object `prompt`, `tool_ids` JSON list, `mcp_bindings` JSON list, `skill_ids` JSON list, `created_at`, `updated_at`, and optional `deleted_at`. Each `mcp_bindings` item SHALL contain an existing `mcp_id` reference and `allowed_tools`, where `['*']` means all currently discovered tools, an empty list means no tools, and concrete values are original MCP tool names.

#### Scenario: Persist wildcard MCP binding
- **WHEN** a user creates or updates an Agent with an MCP binding whose `allowed_tools` is `['*']`
- **THEN** the edit-state stores the MCP ID and wildcard selection without storing a tool catalog or namespace-prefixed names

#### Scenario: Persist selected MCP tools
- **WHEN** a user saves an Agent with concrete original MCP tool names in `allowed_tools`
- **THEN** the edit-state stores those names under the matching MCP binding and does not store full tool definitions

#### Scenario: Migrate legacy MCP ID list
- **WHEN** an existing Agent has legacy `mcp_ids` data during migration or compatibility loading
- **THEN** each legacy ID is represented as a binding with `allowed_tools` equal to `['*']`

### Requirement: Agent configuration JSON must be validated
The system SHALL validate `model_config` and `agent_config` as JSON objects, `tool_ids` and `skill_ids` as JSON lists of valid ID strings, and `mcp_bindings` as a JSON list of objects with valid MCP ID strings and `allowed_tools` values. Each `allowed_tools` value SHALL be an empty list, exactly `['*']`, or a list of non-empty original tool-name strings that does not contain `'*'`.

#### Scenario: Accept valid MCP binding shapes
- **WHEN** a request supplies wildcard, empty, or concrete-name MCP bindings in the supported shape
- **THEN** validation accepts the request before persistence

#### Scenario: Reject mixed wildcard binding
- **WHEN** a request supplies `allowed_tools` containing `'*'` together with a concrete name
- **THEN** validation rejects the request before persistence

#### Scenario: Reject malformed MCP binding
- **WHEN** a request supplies a scalar binding, missing `mcp_id`, or non-string tool names
- **THEN** validation rejects the request before persistence

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, disable, publish, published-version list/detail, and rollback-to-draft under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the database-derived canonical Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a draft spec containing self-contained tool and MCP snapshots; enable and disable SHALL update only database state; soft delete SHALL delete the Agent's managed specs; archive SHALL leave specs unchanged. Publish SHALL create an immutable publication record and materialize the published spec before switching the current published version pointer. Rollback SHALL restore a selected published snapshot to editable draft fields including MCP bindings without changing the current published version. MCP bindings SHALL be validated through live MCP discovery at publication before a usable publication is created.

#### Scenario: Publish selected MCP tools
- **WHEN** an authorized owner publishes an Agent with a concrete MCP allowlist and all names are currently advertised
- **THEN** publication succeeds with the MCP binding captured in the immutable snapshot using original names and frozen self-contained namespace and connection configuration

#### Scenario: Reject stale MCP tool selection
- **WHEN** an Agent publication contains a concrete MCP tool name that live discovery no longer advertises
- **THEN** publication fails without changing the current published version or effective published spec

#### Scenario: Publish wildcard MCP binding
- **WHEN** an Agent publication contains `allowed_tools: ['*']`
- **THEN** publication records wildcard semantics and does not persist a copied MCP tool catalog

#### Scenario: Rollback restores MCP bindings
- **WHEN** an authorized owner rolls back to a version whose snapshot contains MCP bindings
- **THEN** the draft Agent record is restored with those `mcp_bindings` and derived `mcp_ids` and the regenerated draft spec contains self-contained MCP configuration for those bindings

### Requirement: Agent publishing validates tool availability while preserving immutable snapshots
The system SHALL validate every selected builtin or HTTP tool before creating a new Agent publication and SHALL additionally validate every selected MCP binding by resolving its MCP ID, checking that the MCP is enabled and not deleted, discovering the current tool names, validating the binding wildcard or concrete names, and validating every generated `{tool_namespace}_{original_name}` name for uniqueness and supported format. The publication SHALL store the MCP connection configuration, namespace, and binding selection needed for runtime reconstruction without plaintext credentials or LangChain/FastMCP objects.

#### Scenario: Publish with usable MCP binding
- **WHEN** an Agent references an enabled MCP and its selected concrete tools or wildcard are valid at live discovery
- **THEN** the immutable snapshot contains the safe reconstructable MCP configuration and original-name binding

#### Scenario: Reject disabled MCP binding
- **WHEN** an Agent references a disabled or deleted MCP during publication
- **THEN** publication fails with a stable conflict or not-found error and leaves the current published snapshot unchanged

#### Scenario: Reject generated tool-name collision
- **WHEN** two selected MCP bindings would expose the same namespace-prefixed tool name
- **THEN** publication fails before switching the current published version

### Requirement: Agent management web UI must consume lifecycle operations
The Agent web UI SHALL consume the authenticated Agent list, create, detail, update, duplicate, archive, and soft-delete operations through protected management routes, and SHALL refresh or reconcile list data after successful mutations without exposing unsupported publish, run, share, restore, or execution-history actions. The editor SHALL allow selecting an MCP from a searchable, accessible list, SHALL request live discovery when its tool selector is opened, SHALL display original tool names in a responsive dialog, SHALL default a newly selected MCP to all tools represented by `['*']`, and SHALL persist MCP binding objects rather than namespace-prefixed names.

#### Scenario: Search MCP candidates
- **WHEN** a user enters a keyword in the Agent editor MCP search field
- **THEN** the editor requests or filters MCP candidates by case-insensitive matches against MCP name, tool namespace, or description and displays only matching candidates without changing existing bindings

#### Scenario: Show MCP binding state
- **WHEN** the MCP list is rendered
- **THEN** every candidate exposes an accessible checkbox whose state is derived from the local `mcp_bindings`, and unavailable MCPs are visibly identified and cannot be newly bound

#### Scenario: Bind MCP and open tool selector
- **WHEN** a user activates the tool configuration action for an unbound enabled MCP
- **THEN** the editor adds `{mcp_id, allowed_tools: ['*']}` locally, opens a dialog for that MCP, and marks the Agent dirty without issuing an immediate save request

#### Scenario: Open MCP tool selector
- **WHEN** a user opens the tool selector for an enabled MCP binding
- **THEN** the UI requests live discovery, displays returned original tool names without the `tool_namespace` prefix, and presents loading, failure, retry, empty, and no-search-result states in the dialog

#### Scenario: Search discovered MCP tools
- **WHEN** a user enters a keyword in the MCP tool dialog
- **THEN** the dialog filters visible tools by case-insensitive matches against original tool name or description without changing any `allowed_tools` value

#### Scenario: Select subset of MCP tools
- **WHEN** a user changes MCP tool checkboxes from the all-tools state or empty state
- **THEN** the UI updates only that binding's `allowed_tools` to the selected original names, marks the Agent dirty, and never submits namespace-prefixed names or full tool definitions

#### Scenario: Select all or no MCP tools
- **WHEN** a user selects all tools or cancels all selection in the MCP tool dialog
- **THEN** the UI stores `allowed_tools` as `['*']` for all tools or `[]` for no tools, respectively, and the selected count communicates the resulting state

#### Scenario: Cancel one tool from wildcard selection
- **WHEN** a user unchecks one discovered tool while the binding is represented by `allowed_tools: ['*']`
- **THEN** the UI expands the binding to concrete original tool names for all currently discovered tools except the unchecked tool

#### Scenario: Keep selection when dialog closes
- **WHEN** a user closes the MCP tool dialog
- **THEN** the MCP binding and its `allowed_tools` remain unchanged, and reopening the dialog restores the local selection state

#### Scenario: Ignore stale discovery response
- **WHEN** a user switches MCP dialogs or closes the dialog before an earlier discovery response returns
- **THEN** the editor does not apply the stale response to the currently displayed MCP or overwrite its loading/error state

#### Scenario: Operate selector with keyboard and assistive technology
- **WHEN** a keyboard or screen-reader user navigates the MCP selector
- **THEN** labeled search fields, MCP/tool checkboxes, dialog title/description, close action, status messages, and visible focus states expose equivalent operations and closing the dialog returns focus to its trigger
