# agent-management-ui Specification

## Purpose
TBD

## Requirements

### Requirement: Agent UI must provide an authenticated management entry
The web application SHALL expose protected routes for Agent listing, creation, and edit-state detail under `/agents`, `/agents/new`, and `/agents/:agentId`, and SHALL render them inside the existing application layout.

#### Scenario: Authenticated user opens Agent list
- **WHEN** an authenticated user navigates to `/agents`
- **THEN** the application renders the Agent management list with the existing header, sidebar, theme, and navigation context

#### Scenario: Unauthenticated user opens Agent list
- **WHEN** an unauthenticated user navigates to an Agent route
- **THEN** the existing protected-route behavior redirects them to authentication without rendering Agent data

### Requirement: Agent list UI must support server-side search and pagination
The Agent list SHALL provide a keyword input, page controls, loading state, empty state, and no-result state, and SHALL request the backend list endpoint with `keyword`, `page`, and `page_size` rather than filtering only in the browser.

#### Scenario: Search by name or description
- **WHEN** a user enters a keyword and submits or pauses typing according to the search interaction
- **THEN** the UI requests the Agent list with the keyword, resets to the first page, and renders matching accessible Agents

#### Scenario: Paginate Agent results
- **WHEN** a user selects another page
- **THEN** the UI requests that page from the backend and renders the returned items and total metadata

#### Scenario: Empty Agent list
- **WHEN** the list response contains no Agents and no active search keyword
- **THEN** the UI displays an empty-state explanation and a primary action to create an Agent

#### Scenario: Search has no result
- **WHEN** the list response contains no Agents while a keyword or filter is active
- **THEN** the UI displays a no-result message and an action to clear the current search

### Requirement: Agent list UI must expose safe management actions
The Agent list SHALL display each Agent's name, description, status, enabled state, model summary, updated time, and accessible action menu for edit, duplicate, archive, soft delete, and enable/disable.

#### Scenario: Open Agent editor
- **WHEN** a user activates the edit action for an Agent
- **THEN** the application navigates to that Agent's edit route

#### Scenario: Toggle Agent enabled state
- **WHEN** a user activates the enabled switch for an Agent
- **THEN** the UI calls the corresponding enable or disable endpoint, keeps the Agent in the management list, and reflects the server response after success

#### Scenario: Toggle failure
- **WHEN** the enable or disable request fails
- **THEN** the UI restores the prior switch value, keeps the Agent data intact, and displays an accessible error message

#### Scenario: Duplicate Agent
- **WHEN** a user confirms the duplicate action
- **THEN** the UI calls the duplicate endpoint, reports success, and opens or links to the newly created draft Agent

#### Scenario: Archive Agent
- **WHEN** a user confirms the archive action
- **THEN** the UI calls the archive endpoint, reports success, and removes the archived Agent from the default list

#### Scenario: Soft delete Agent
- **WHEN** a user confirms the delete action
- **THEN** the UI calls the delete endpoint, reports success, and removes the soft-deleted Agent from the list without claiming permanent deletion

### Requirement: Agent editor must organize editable configuration by domain
The Agent editor SHALL provide separate accessible sections for basic information, model selection and parameters, system prompt, Agent parameters, tools, MCP, and skills. On desktop-sized viewports, the editor SHALL present a compact configuration workspace with an internal fixed navigation column and an independently scrolling form column. On narrow viewports, the configuration and debug workspaces SHALL remain usable in a vertical arrangement without horizontal overflow.

#### Scenario: Create a draft Agent
- **WHEN** a user opens `/agents/new`
- **THEN** the UI renders an empty editor with basic fields, optional model selection, empty JSON objects/lists represented by form defaults, a Chinese system prompt template, and a save action

#### Scenario: Edit an existing Agent
- **WHEN** an authorized user opens `/agents/:agentId`
- **THEN** the UI loads the complete edit-state representation and populates all corresponding configuration sections without replacing the server system prompt with the new-Agent template

#### Scenario: Navigate editor sections
- **WHEN** a user activates an editor navigation item on desktop or a collapsible section on mobile
- **THEN** the UI brings the corresponding configuration section into view without losing unsaved values, and desktop navigation remains visible while the form scrolls

### Requirement: Agent editor must expose persisted Agent type and structured configuration controls
The editor SHALL provide an Agent type selector for `react` and `planning` with `react` as the default, SHALL select an available chat model from the public model catalog rather than requiring users to enter a model ID, and SHALL edit model and Agent parameters through typed controls instead of raw JSON textareas.

#### Scenario: New Agent defaults to ReAct
- **WHEN** a user opens the new Agent editor
- **THEN** the Agent type selector is set to `react` and the user can choose `planning`

#### Scenario: Select an available model
- **WHEN** the public model catalog loads successfully
- **THEN** the editor offers enabled chat models by alias, provider, and model name and stores the selected model ID in the Agent values

#### Scenario: Model catalog is empty or unavailable
- **WHEN** no enabled chat models are returned or the catalog request fails
- **THEN** the editor displays an actionable empty/error state and does not ask the user to type an internal model ID

#### Scenario: Configure model parameters with controls
- **WHEN** a user edits temperature, top-p, max tokens, timeout, retry count, or thinking settings
- **THEN** the editor stores validated typed values in the corresponding `model_config` object fields without presenting a raw JSON editor, and the Thinking enabled field is changed through the accessible Switch

#### Scenario: Disable Thinking effort control
- **WHEN** a user disables Thinking after selecting an effort
- **THEN** the editor disables the effort control, keeps its selected value in local form state, and does not expose an active effort control while Thinking is disabled

#### Scenario: Configure Agent parameters with controls
- **WHEN** a user edits maximum iterations
- **THEN** the editor validates the numeric value and stores it in the `agent_config.max_iterations` field without presenting a raw JSON editor

#### Scenario: Existing Agent configurations are loaded
- **WHEN** an Agent with model and Agent configuration is opened for editing
- **THEN** the editor populates the typed controls from `model_config`, `agent_config`, `agent_type`, and `model_id`

The editor SHALL validate required text fields, object-shaped model and Agent configurations, and string-list resource IDs before sending a mutation, and SHALL display errors next to the relevant field or section.

#### Scenario: Invalid required field
- **WHEN** a user attempts to save an invalid or empty required name
- **THEN** the UI prevents submission and displays an actionable field-level validation message

#### Scenario: Invalid advanced JSON
- **WHEN** a user enters malformed JSON in an advanced configuration editor
- **THEN** the UI prevents submission and identifies the invalid configuration without issuing the mutation request

#### Scenario: Server validation failure
- **WHEN** the backend returns a validation or permission error
- **THEN** the UI preserves the user's draft values and displays the returned error in a page-level or field-level message

### Requirement: Agent editor must communicate persistence state
The editor SHALL distinguish saved, dirty, saving, and failed states, disable duplicate submissions while saving, and warn before navigation away with unsaved changes. The enabled state SHALL be displayed as a server-managed list control rather than an editable configuration field in the editor.

#### Scenario: Save Agent changes
- **WHEN** a user submits valid changes
- **THEN** the UI disables the save action while the request is pending, replaces local data with the response, clears the dirty state, and displays success feedback

#### Scenario: Editing a published Agent
- **WHEN** a user edits an Agent whose current status is `published` and saves it
- **THEN** the UI reflects the returned `draft` status and explains that editing resets the status to draft

#### Scenario: Leave with unsaved changes
- **WHEN** a user attempts to navigate away while the editor is dirty
- **THEN** the UI asks for confirmation before discarding the unsaved values

### Requirement: Agent resource selectors must support unavailable resource APIs
The tools, MCP, and skills sections SHALL expose a replaceable resource service boundary and SHALL render loading, empty, unavailable, and error states without requiring users to enter internal IDs manually as the default flow.

#### Scenario: No resources available
- **WHEN** a resource selector has no candidate resources
- **THEN** the UI explains that no resources are available and keeps the Agent form usable for other fields

#### Scenario: Remove bound resource
- **WHEN** a user removes a currently bound tool, MCP, or skill
- **THEN** the UI removes only that ID from the local list and includes the updated list in the next save

### Requirement: Agent UI must be responsive and accessible
The Agent UI SHALL use existing theme variables and shared components, provide visible keyboard focus, accessible labels for icon-only actions, adequate touch targets, contrast-compliant status text, and responsive layouts without horizontal scrolling on supported mobile widths.

#### Scenario: Mobile Agent list
- **WHEN** a user views the list below the desktop breakpoint
- **THEN** the UI renders Agent cards with essential metadata and accessible actions without requiring horizontal table scrolling

#### Scenario: Keyboard interaction
- **WHEN** a keyboard user tabs through the list or editor
- **THEN** focus order follows the visual order and every action, field, dialog, and section can be operated with an accessible name

#### Scenario: Reduced motion preference
- **WHEN** the user enables reduced motion at the operating-system level
- **THEN** Agent UI transitions and animations respect the existing reduced-motion behavior

### Requirement: Agent UI must not expose unsupported lifecycle actions
The Agent UI SHALL NOT render an actionable publish, run, share, restore, or execution-history control until the corresponding backend capability exists.

#### Scenario: Published status without publish action
- **WHEN** an Agent has status `published`
- **THEN** the UI displays the status and edit-state explanation but does not offer a publish button or claim that the row is a runtime snapshot
