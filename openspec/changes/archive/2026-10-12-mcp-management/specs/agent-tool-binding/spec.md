## ADDED Requirements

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
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, disable, publish, published-version list/detail, and rollback-to-draft under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the database-derived canonical Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a draft spec; enable and disable SHALL update only database state; soft delete SHALL delete the Agent's managed specs; archive SHALL leave specs unchanged. Publish SHALL create an immutable publication record and materialize the published spec before switching the current published version pointer. Rollback SHALL restore a selected published snapshot to editable draft fields without changing the current published version. MCP bindings SHALL be validated through live MCP discovery at publication before a usable publication is created.

#### Scenario: Publish selected MCP tools
- **WHEN** an authorized owner publishes an Agent with a concrete MCP allowlist and all names are currently advertised
- **THEN** publication succeeds with the MCP binding captured in the immutable snapshot using original names and frozen namespace configuration

#### Scenario: Reject stale MCP tool selection
- **WHEN** an Agent publication contains a concrete MCP tool name that live discovery no longer advertises
- **THEN** publication fails without changing the current published version or effective published spec

#### Scenario: Publish wildcard MCP binding
- **WHEN** an Agent publication contains `allowed_tools: ['*']`
- **THEN** publication records wildcard semantics and does not persist a copied MCP tool catalog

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
The Agent web UI SHALL consume the authenticated Agent list, create, detail, update, duplicate, archive, and soft-delete operations through protected management routes, and SHALL refresh or reconcile list data after successful mutations without exposing unsupported publish, run, share, restore, or execution-history actions. The editor SHALL allow selecting an MCP, request live discovery only when its tool selector is opened, display original tool names, default the selection to all tools represented by `['*']`, and persist MCP binding objects rather than namespace-prefixed names.

#### Scenario: Open MCP tool selector
- **WHEN** a user opens the tool selector for an enabled MCP binding
- **THEN** the UI requests live discovery and displays returned original tool names without the `tool_namespace` prefix

#### Scenario: Select subset of MCP tools
- **WHEN** a user changes MCP tool checkboxes
- **THEN** the UI updates only that binding's `allowed_tools` to the selected original names and marks the Agent dirty without persisting immediately

#### Scenario: Select all MCP tools
- **WHEN** a user chooses the all-tools option
- **THEN** the UI stores `allowed_tools` as `['*']` rather than copying the current discovered tool list
