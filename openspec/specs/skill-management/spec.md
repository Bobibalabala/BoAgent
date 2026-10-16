## Purpose

定义 Skill 的创建、存储、校验、访问权限和生命周期保护规则。
## Requirements
### Requirement: Create a Skill from a template
The system SHALL allow an authenticated user to create a Skill from a server-generated minimal valid Skill directory. The persisted Skill record MUST use `skill_id` as its primary identifier, default to private visibility, and record each stored file's relative path and object `object_key` in the Skill file manifest.

#### Scenario: Create a private Skill from the default template
- **WHEN** an authenticated user submits a valid Skill name and description without an archive
- **THEN** the system generates a valid `SKILL.md`, uploads the template files to the configured default bucket `boagent`, creates one `skills` record with `skill_id`, and stores the file manifest with object keys

#### Scenario: Template upload fails
- **WHEN** any template file cannot be uploaded or the database record cannot be committed
- **THEN** the system MUST NOT return a successfully created Skill and MUST attempt to delete all objects uploaded for that creation

### Requirement: Import a Skill from a ZIP archive
The system SHALL accept a ZIP archive, safely extract it, validate the extracted Skill structure, upload extracted files individually to the default object-storage bucket, and persist one Skill record only after all uploads succeed.

#### Scenario: Import a valid archive
- **WHEN** a user uploads a ZIP containing one valid Skill root with `SKILL.md`
- **THEN** the system extracts and validates the archive, uploads each file, records its relative path and object `object_key` in the manifest, and creates the Skill record

#### Scenario: Reject an unsafe or invalid archive
- **WHEN** the archive contains path traversal, absolute paths, symbolic links, encrypted entries, excessive size/file count, or an invalid Skill structure
- **THEN** the system MUST reject the request, create no Skill record, and delete any temporary or already-uploaded objects

### Requirement: Validate Agent Skills format
The system SHALL validate every newly created or imported Skill before persisting it. A valid Skill MUST contain a root `SKILL.md` whose frontmatter includes `name` and `description`, and all persisted file paths MUST be normalized relative paths within the Skill root.

#### Scenario: Missing required metadata
- **WHEN** `SKILL.md` is missing or its frontmatter cannot be parsed or lacks `name` or `description`
- **THEN** validation MUST fail with a client-visible validation error and no Skill record MUST be created

#### Scenario: Valid metadata and paths
- **WHEN** `SKILL.md` has valid required metadata and every file path is safe and relative
- **THEN** validation MUST succeed and return a normalized file manifest for storage

### Requirement: Store Skill files by object key
The system SHALL store Skill files in object storage under a Skills-owned namespace. The bucket name SHALL be defined by the Skills domain with default value `boagent`; the database MUST store object keys but MUST NOT store bucket names.

#### Scenario: Persist a file manifest
- **WHEN** a Skill file is stored
- **THEN** its manifest entry MUST contain the relative `path`, an object key under `skills/{skill_id}/` that appends that path, byte `size`, and `content_type`, while the database record contains no bucket field

#### Scenario: Update a Skill file
- **WHEN** the owner edits or replaces an existing file
- **THEN** the system MUST write the object through the storage client and update the corresponding manifest entry atomically from the application's perspective

#### Scenario: Delete a Skill file
- **WHEN** the owner deletes a file other than the required `SKILL.md`
- **THEN** the system MUST delete its object and remove its manifest entry; deleting `SKILL.md` MUST be rejected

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

### Requirement: Protect Skills referenced by Agents
The system SHALL prevent destructive visibility changes and deletion while any Agent references the Skill through `skill_ids`.

#### Scenario: Make a referenced public Skill private
- **WHEN** the owner requests changing `is_public` from public to private and any Agent references the Skill
- **THEN** the system MUST reject the request with a conflict response

#### Scenario: Delete a referenced Skill
- **WHEN** the owner requests deleting a Skill referenced by any Agent, including the owner's own Agent
- **THEN** the system MUST reject the request with a conflict response and preserve all objects and the Skill record

#### Scenario: Change or delete an unreferenced Skill
- **WHEN** the owner changes visibility for an unreferenced Skill or deletes an unreferenced Skill
- **THEN** the system MUST permit the operation subject to normal authorization and storage cleanup rules

### Requirement: Store fixed enum fields as numeric codes
The system SHALL store fixed, code-defined enum fields such as Skill status as stable numeric codes rather than enum name strings. Codes MUST NOT be reused or renumbered after release.

#### Scenario: Persist a Skill status
- **WHEN** the system writes a Skill lifecycle status
- **THEN** the database MUST store its numeric code and the application MUST map that code to the domain enum

#### Scenario: Retire a status code
- **WHEN** a status is deprecated
- **THEN** its numeric code MUST remain reserved and MUST NOT be reassigned to a different status
