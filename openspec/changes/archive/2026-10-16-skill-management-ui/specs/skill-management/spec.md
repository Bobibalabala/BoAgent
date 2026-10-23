## MODIFIED Requirements

### Requirement: Manage Skill visibility and access
The system SHALL support private and public Skills, defaulting new Skills to private. A private Skill SHALL be usable only by its owner; a public Skill SHALL be discoverable and bindable by other users, while modification, visibility changes, and deletion remain owner-only. Objects SHALL remain private in storage and require authenticated API access. The frontend SHALL present the resulting visibility and access state, expose owner-only management controls, and render accessible public Skills as read-only for non-owners.

#### Scenario: Bind a public Skill from another user
- **WHEN** a user binds a public Skill to an Agent they own
- **THEN** the binding MUST be allowed without granting the user permission to modify or delete the Skill

#### Scenario: Bind a private Skill from another user
- **WHEN** a user attempts to bind a private Skill owned by someone else
- **THEN** the system MUST reject the binding as unauthorized

#### Scenario: Non-owner manages a public Skill
- **WHEN** a non-owner attempts to edit, change visibility, or delete a public Skill
- **THEN** the system MUST reject the operation as unauthorized

#### Scenario: Non-owner opens a public Skill in the management UI
- **WHEN** a non-owner opens an accessible public Skill in the frontend
- **THEN** the frontend MUST allow metadata and file content viewing while hiding or disabling file editing, visibility, and deletion controls

#### Scenario: Owner changes visibility in the management UI
- **WHEN** the owner confirms a visibility change in the frontend
- **THEN** the frontend MUST call the visibility API and reflect the returned visibility, while displaying any authorization or reference conflict returned by the backend
