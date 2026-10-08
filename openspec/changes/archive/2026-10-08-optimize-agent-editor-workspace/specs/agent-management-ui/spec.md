## MODIFIED Requirements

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
The editor SHALL provide an Agent type selector for `react` and `planning` with `react` as the default, SHALL select an available chat model from the public model catalog rather than requiring users to enter a model ID, and SHALL edit model and Agent parameters through typed controls instead of raw JSON textareas. The Thinking enabled control SHALL be rendered as an accessible shared Switch, and its effort control SHALL be unavailable while Thinking is disabled.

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
