## MODIFIED Requirements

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
