## MODIFIED Requirements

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
