## MODIFIED Requirements

### Requirement: Agent tool binding uses the real usable tool catalog
The frontend SHALL load Agent tool options from the authenticated tool catalog and SHALL display a searchable, scrollable list of enabled, non-deleted tools. Each item SHALL show whether it is bound based on the Agent's `tool_ids`. New selections SHALL be limited to implementation-available tools. Existing selected tools that become unavailable SHALL remain visible with an explicit warning and SHALL not be silently removed; users SHALL be able to remove such a binding. The Agent edit-state SHALL persist only tool IDs.

#### Scenario: Agent editor loads and searches enabled tools
- **WHEN** a user opens the tools section or enters a search keyword
- **THEN** the editor requests the default or matching enabled catalog page and displays each result's type, description, implementation state, and binding checkbox

#### Scenario: Existing unavailable binding is visible and removable
- **WHEN** an Agent draft contains a tool ID that is no longer implementation-available
- **THEN** the editor preserves that selected ID, displays an explicit warning, permits unbinding, and does not permit binding it again

#### Scenario: Agent cannot publish unavailable binding
- **WHEN** a user attempts to publish an Agent whose selected tool is disabled, unavailable, or missing
- **THEN** the backend rejects publication without changing the current published version or published snapshot

#### Scenario: Agent saves tool IDs without definitions
- **WHEN** a user saves an Agent with selected tools
- **THEN** the create or update request persists the selected IDs only and does not accept client-provided tool definitions as authoritative configuration
