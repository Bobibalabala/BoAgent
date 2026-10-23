## ADDED Requirements

### Requirement: Agent workspace configuration
The system SHALL configure workspace access as an Agent runtime capability, not as a user-created tool binding. Newly created Agents SHALL enable workspace access by default, and Agent owners SHALL be able to disable it in edit configuration. Published Agent snapshots SHALL preserve the workspace setting used by published execution.

#### Scenario: Newly created Agent has workspace enabled
- **WHEN** a user creates an Agent without specifying a workspace setting
- **THEN** the Agent configuration SHALL enable workspace access

#### Scenario: Owner disables workspace access
- **WHEN** an Agent owner saves an edit configuration with workspace access disabled
- **THEN** subsequent execution using that configuration SHALL NOT expose workspace file tools

#### Scenario: Published workspace setting is stable
- **WHEN** an Agent is published with workspace access enabled or disabled
- **THEN** execution of that published version SHALL use the setting captured in its published snapshot

### Requirement: Session-scoped persistent workspace
The system SHALL provide each enabled Agent Session a persistent local workspace. Published execution SHALL use `AI_DIR/{WORKSPACE_DIR}/{user_id}/{agent_id}/{session_id}/`, where `WORKSPACE_DIR` defaults to `workspaces`. Debug execution SHALL use the isolated `AI_DIR/{WORKSPACE_DEBUG_DIR}/{user_id}/{agent_id}/{session_id}/`, where `WORKSPACE_DEBUG_DIR` defaults to `workspaces_debug`. Both directory names SHALL be configurable by environment variables. All turns in the same mode and Session SHALL reuse its workspace. Workspaces SHALL NOT be shared across distinct users, Agents, Sessions, or execution modes.

#### Scenario: First turn initializes workspace
- **WHEN** the first turn for an enabled Agent Session starts
- **THEN** the system SHALL create the Session workspace if it does not already exist

#### Scenario: Later turn reuses workspace
- **WHEN** a subsequent turn runs for the same user, Agent, and Session
- **THEN** files written by earlier turns SHALL remain available in the same workspace

#### Scenario: Different Session is isolated
- **WHEN** two Sessions differ in user, Agent, or Session identifier
- **THEN** each SHALL resolve to a distinct workspace root and SHALL NOT read or modify the other's files

#### Scenario: Workspace disabled
- **WHEN** an Agent runs with workspace access disabled
- **THEN** the system SHALL NOT create or expose a workspace for that execution

### Requirement: Bounded workspace file operations
The system SHALL provide enabled Agents with file listing, reading, searching, file creation, overwrite, and editing operations scoped to the Session workspace. The system SHALL reject file deletion and command or script execution. The system SHALL NOT expose arbitrary host filesystem paths.

#### Scenario: Read and write within workspace
- **WHEN** an enabled Agent lists, reads, searches, creates, overwrites, or edits a path within its workspace
- **THEN** the operation SHALL apply only to that Session's workspace

#### Scenario: Reject path traversal
- **WHEN** an Agent requests a path that traverses outside its workspace, including through a symbolic link
- **THEN** the operation SHALL be rejected without accessing an outside path

#### Scenario: Reject file deletion
- **WHEN** an Agent requests deletion of a workspace file
- **THEN** the system SHALL reject the operation and preserve the file

#### Scenario: No command execution capability
- **WHEN** an Agent attempts to invoke shell or script execution through workspace capabilities
- **THEN** no execution tool SHALL be available and no command SHALL run

### Requirement: Framework-independent workspace behavior
The system SHALL provide the same workspace path scope and permitted file-operation semantics to React and Planning Agents while adapting the integration to each Agent runtime framework.

#### Scenario: React Agent accesses workspace
- **WHEN** a React Agent has workspace enabled
- **THEN** it SHALL receive the permitted workspace file operations through its runtime adapter

#### Scenario: Planning Agent accesses workspace
- **WHEN** a Planning Agent has workspace enabled
- **THEN** it SHALL receive the same permitted workspace file operations through its runtime adapter without gaining command execution

#### Scenario: Both runtimes enforce the same isolation
- **WHEN** either runtime requests a path outside its Session workspace
- **THEN** the request SHALL be rejected according to the same platform path and isolation rules

### Requirement: Centralized Agent creation
The system SHALL create React and Planning Agent runtimes only through Creators in `core/aicore/agent`. Workspace components SHALL provide tools, middleware, or backend capabilities and SHALL NOT create or return Agent runtimes.

#### Scenario: Agent Creator owns framework construction
- **WHEN** a React or Planning runtime is assembled with workspace enabled
- **THEN** its registered Creator in `core/aicore/agent` SHALL call the corresponding framework Agent factory
- **AND** workspace components SHALL only contribute bounded file-operation capabilities

#### Scenario: Planning workspace restrictions cover supported subagents
- **WHEN** a Planning Agent is assembled with workspace enabled
- **THEN** the main Agent and each supported subagent SHALL use the active Session backend and expose only `ls`, `read_file`, `write_file`, `edit_file`, `glob`, and `grep`
- **AND** `delete`, `execute`, shell, and script execution SHALL NOT be exposed
- **AND** the Creator SHALL reject subagent forms whose filesystem access cannot be constrained to the Session workspace

### Requirement: Workspace persistence and deployment
The system SHALL store workspaces under `AI_DIR` and SHALL preserve files across application process restarts when `AI_DIR` is backed by persistent storage. Deployments using multiple application instances SHALL use a shared workspace filesystem or otherwise ensure Session turns access the same persistent workspace.

#### Scenario: Restart with persistent AI_DIR
- **WHEN** the application restarts while `AI_DIR` remains on persistent storage
- **THEN** an existing Session SHALL be able to access its prior workspace files

#### Scenario: Separate local disks across instances
- **WHEN** multiple application instances use independent local `AI_DIR` storage
- **THEN** the deployment SHALL NOT claim cross-instance workspace consistency
