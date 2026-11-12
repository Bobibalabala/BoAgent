## ADDED Requirements

### Requirement: Dashboard navigation entry
The sidebar "工作台" group SHALL contain a dashboard entry pointing to `/`, placed before the Agent, Skill, model, and tool entries. The entry SHALL use an icon, a text label, and the same tooltip metadata as other nav items so the collapsed sidebar remains usable.

#### Scenario: Dashboard entry is present and first
- **WHEN** an authenticated user views the sidebar
- **THEN** the workspace group's first nav item is the dashboard entry labeled with the dashboard name, linking to `/`

#### Scenario: Dashboard entry highlights only on the dashboard route
- **WHEN** the user is on `/`
- **THEN** the dashboard nav item is marked active

#### Scenario: Other routes do not highlight the dashboard entry
- **WHEN** the user is on `/agents` or any other non-root route
- **THEN** the dashboard nav item is not marked active, while the matching section's nav item is

#### Scenario: Collapsed sidebar keeps the entry usable
- **WHEN** the sidebar is collapsed and the user hovers the dashboard entry
- **THEN** the tooltip shows the dashboard label, same as other nav items
