## ADDED Requirements

### Requirement: Materialized Skill metadata is available without per-turn file parsing
The system SHALL treat the `SKILL.md` frontmatter `name` and `description` as the authoritative Skill metadata source. Skill creation and updates that change `SKILL.md` SHALL validate and persist these values into the existing Skill metadata index, and runtime Agent assembly SHALL use the index rather than reopening every `SKILL.md` on each turn. A bound Skill's runtime metadata SHALL include its stable `skill_id`, `name`, `description`, and read-only `instructions_file` path `/skills/<skill_id>/SKILL.md`.

#### Scenario: Update metadata from SKILL.md
- **WHEN** a Skill is created or its `SKILL.md` is replaced with valid frontmatter
- **THEN** the system persists the frontmatter name and description as the Skill metadata index and makes them available for Agent spec generation

#### Scenario: Reject invalid metadata update
- **WHEN** a Skill `SKILL.md` replacement lacks valid name or description frontmatter
- **THEN** the update fails before the manifest is accepted and the previously indexed metadata remains unchanged

#### Scenario: Generate an instructions entry without reading the full Skill
- **WHEN** execution assembles an Agent with a bound materialized Skill
- **THEN** the runtime metadata contains the Skill ID, indexed name, indexed description, and `/skills/<skill_id>/SKILL.md` entry path without injecting the full file content

### Requirement: Bound Skills remain readable when Session workspace is disabled
The system SHALL expose the bound Skill directory through the existing filesystem capability regardless of `workspace_enabled`. The `/skills/<skill_id>/...` namespace SHALL remain readable, searchable, and listable as real local files, while all Skill writes and edits remain rejected. `workspace_enabled` SHALL control only the additional ordinary Session workspace read/write root.

#### Scenario: Read Skill without ordinary workspace
- **WHEN** an Agent has bound Skills and `workspace_enabled` is false
- **THEN** the Agent receives the existing filesystem tool set and can list and read the bound Skill's `SKILL.md`, but cannot write ordinary Session files

#### Scenario: Read Skill with ordinary workspace
- **WHEN** an Agent has bound Skills and `workspace_enabled` is true
- **THEN** the same filesystem tool set can read Skill files and can read/write ordinary Session workspace files, while Skill files remain read-only

The system SHALL materialize each available Skill's manifest-listed files from the Skills-owned object storage namespace into a configured persistent local Skill root before accepting application traffic. The database Skill records and their file manifests SHALL be the authoritative inventory; the synchronizer MUST NOT infer Skill contents by listing arbitrary objects in the bucket. Each Skill SHALL be materialized under a stable directory derived from its `skill_id`, preserving normalized relative file paths.

#### Scenario: Startup materializes all available Skills
- **WHEN** application startup has initialized the database and object storage is available
- **THEN** every eligible Skill record and every file in its manifest is present under the configured local root before the lifespan enters its serving phase

#### Scenario: Startup fails when an object cannot be downloaded
- **WHEN** any manifest-listed object cannot be downloaded or written during full startup synchronization
- **THEN** startup fails, the application does not accept traffic, and the failed Skill's previously materialized directory is not replaced by a partial directory

#### Scenario: Startup removes stale local Skill directories after successful synchronization
- **WHEN** all eligible Skills have been materialized successfully and the local root contains a Skill directory absent from the eligible database inventory
- **THEN** the synchronizer removes that stale Skill directory without deleting files outside the configured Skill root

### Requirement: Replace a Skill directory only after complete materialization
The system SHALL download each Skill into a unique staging directory located on the same filesystem as the configured Skill root, validate manifest paths and file completeness, and replace the active `<skill_id>` directory only after the full Skill has been materialized successfully. A failed materialization MUST clean its staging data and preserve the previous active directory.

#### Scenario: Replace a Skill after complete staging
- **WHEN** every manifest-listed file for a Skill is downloaded and validated in staging
- **THEN** the synchronizer replaces that Skill's active local directory with the complete staged directory

#### Scenario: Preserve prior materialization on failure
- **WHEN** a file download, path validation, or local write fails before replacement
- **THEN** the synchronizer removes the incomplete staging directory and preserves the previous active Skill directory

### Requirement: Update local materialization after Skill management changes
The system SHALL synchronize the complete local directory for a Skill after successful creation, file addition, file update, or file deletion, and SHALL remove its local directory after successful Skill deletion. A management operation MUST NOT report successful local synchronization when the corresponding materialization or cleanup fails.

#### Scenario: Create a Skill
- **WHEN** Skill creation persists its record and complete manifest successfully
- **THEN** the system materializes all files for the new Skill under its local `<skill_id>` directory

#### Scenario: Add or update a Skill file
- **WHEN** an owner adds or updates a file and the Skill manifest is successfully persisted
- **THEN** the system rematerializes the Skill from the complete manifest so the local file content matches the manifest

#### Scenario: Delete a Skill file
- **WHEN** an owner deletes a non-required file and the updated manifest is successfully persisted
- **THEN** the system rematerializes the Skill so the deleted file is absent from the local directory

#### Scenario: Delete a Skill
- **WHEN** an authorized deletion removes an unreferenced Skill record and its S3 objects
- **THEN** the system removes exactly that Skill's local materialized directory

### Requirement: Keep Skill materialization within the Skill root
The system SHALL normalize every manifest path and ensure every resulting local target remains within both the Skill's staging directory during download and the Skill root during final access. The synchronizer MUST reject path traversal, absolute paths, and symbolic links that would allow access outside the Skill directory.

#### Scenario: Reject a path escaping the Skill directory
- **WHEN** a manifest entry contains an absolute path or traversal component that resolves outside its Skill directory
- **THEN** materialization fails without writing outside the configured Skill root

#### Scenario: Preserve regular Skill files
- **WHEN** a valid manifest contains nested relative files
- **THEN** the synchronizer creates their parent directories and writes each file as a regular local file under the Skill directory

### Requirement: Expose only bound Skills as real read-only Agent files
The system SHALL expose each Agent's bound, successfully materialized Skills as real local files through the Agent workspace file operations. The Skill namespace SHALL support directory listing, file discovery, search, and reading through the existing file tools. It SHALL be read-only: write and edit operations MUST reject all paths in the Skill namespace. An Agent MUST NOT access an unbound Skill, the Skill repository root, or paths outside an authorized Skill directory.

#### Scenario: Agent discovers and reads a bound Skill
- **WHEN** an Agent is assembled with a bound Skill whose directory is materialized
- **THEN** its existing filesystem tools can list the Skill directory and read `SKILL.md` and nested manifest-listed files from their real local paths

#### Scenario: Agent cannot discover or read an unbound Skill
- **WHEN** an Agent attempts to list or read a Skill that is present in the central local root but not in its selected runtime spec
- **THEN** the workspace denies access and does not reveal the unbound Skill's files

#### Scenario: Agent cannot modify Skill files
- **WHEN** an Agent invokes a write or edit operation targeting any path under its Skill namespace
- **THEN** the operation is rejected and the underlying local Skill file remains unchanged

#### Scenario: Ordinary workspace files remain writable
- **WHEN** an Agent writes or edits a path in its permitted Session workspace outside the Skill namespace
- **THEN** the existing workspace write behavior remains available

#### Scenario: Reject traversal from the Skill namespace
- **WHEN** an Agent supplies a path containing traversal or a symlink resolves outside the bound Skill directory
- **THEN** the workspace rejects the operation and does not access another Skill or host path
