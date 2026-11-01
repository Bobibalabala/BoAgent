## ADDED Requirements

### Requirement: Maintain Skill metadata from SKILL.md frontmatter
The system SHALL use the root `SKILL.md` frontmatter as the sole source of a Skill's `name` and `description`. On Skill creation and any update to `SKILL.md`, it SHALL validate and persist those values to the existing Skill metadata fields before accepting the resulting manifest. Runtime consumers SHALL be able to use these indexed values without reading the file on every turn.

#### Scenario: Create Skill metadata from frontmatter
- **WHEN** a valid Skill is created with `SKILL.md` frontmatter containing `name` and `description`
- **THEN** the Skill record stores those normalized values as its metadata index

#### Scenario: Update Skill metadata from replacement file
- **WHEN** the owner replaces `SKILL.md` with valid frontmatter
- **THEN** the Skill record updates its indexed name and description together with the file manifest

#### Scenario: Reject metadata-less replacement
- **WHEN** the owner replaces `SKILL.md` without valid name or description frontmatter
- **THEN** the operation is rejected and the prior Skill file, manifest, and indexed metadata remain effective


### Requirement: Store Skill files by object key
The system SHALL store Skill files in object storage under a Skills-owned namespace. The bucket name SHALL be defined by the Skills domain with default value `boagent`; the database MUST store object keys but MUST NOT store bucket names. After a Skill file manifest is successfully persisted, the Skills application SHALL synchronize the complete Skill directory into the configured local materialization root; a management operation MUST NOT report successful synchronization when that local update fails.

#### Scenario: Persist a file manifest
- **WHEN** a Skill file is stored
- **THEN** its manifest entry MUST contain the relative `path`, an object key under `skills/{skill_id}/` that appends that path, byte `size`, and `content_type`, while the database record contains no bucket field

#### Scenario: Update a Skill file
- **WHEN** the owner edits or replaces an existing file
- **THEN** the system MUST write the object through the storage client, update the corresponding manifest entry atomically from the application's perspective, and rematerialize the complete Skill directory from the resulting manifest

#### Scenario: Delete a Skill file
- **WHEN** the owner deletes a file other than the required `SKILL.md`
- **THEN** the system MUST delete its object, remove its manifest entry, and rematerialize the Skill directory so the deleted file is absent; deleting `SKILL.md` MUST be rejected

### Requirement: Protect Skills referenced by Agents
The system SHALL prevent destructive visibility changes and deletion while any Agent references the Skill through `skill_ids`. A successfully deleted unreferenced Skill SHALL also have its local materialized directory removed.

#### Scenario: Make a referenced public Skill private
- **WHEN** the owner requests changing `is_public` from public to private and any Agent references the Skill
- **THEN** the system MUST reject the request with a conflict response

#### Scenario: Delete a referenced Skill
- **WHEN** the owner requests deleting a Skill referenced by any Agent, including the owner's own Agent
- **THEN** the system MUST reject the request with a conflict response and preserve all objects, the Skill record, and the local materialized directory

#### Scenario: Change or delete an unreferenced Skill
- **WHEN** the owner changes visibility for an unreferenced Skill or deletes an unreferenced Skill
- **THEN** the system MUST permit the operation subject to normal authorization and storage cleanup rules, and a successful deletion MUST remove the Skill's local materialized directory
