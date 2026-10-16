# skill-management-ui Specification

## Purpose
TBD - created by archiving change skill-management-ui. Update Purpose after archive.
## Requirements
### Requirement: Provide a Skill management entry point
The frontend SHALL expose Skill management to authenticated users through the workspace navigation and SHALL provide routes for listing, creating, and viewing a Skill. The Skill navigation item MUST NOT be restricted to administrators.

#### Scenario: Authenticated user opens Skill management
- **WHEN** an authenticated user selects “Skill 管理” in the workspace navigation
- **THEN** the application SHALL navigate to `/skills` and render the Skill list page

#### Scenario: Unauthenticated user opens a Skill route
- **WHEN** an unauthenticated user requests `/skills`, `/skills/new`, or `/skills/:skillId`
- **THEN** the application SHALL apply the existing protected-route behavior and SHALL NOT expose Skill data

### Requirement: List and filter accessible Skills
The Skill list page SHALL load the current user's owned or publicly visible Skills through the existing Skill API and SHALL display each Skill's name, description, visibility, status, file count, and update time. The page SHALL provide text search over name/description and visibility filtering.

#### Scenario: Render loaded Skills
- **WHEN** the Skill list request succeeds with accessible Skills
- **THEN** the page SHALL render a card or row for each Skill with its metadata and an action to open its detail page

#### Scenario: Search and filter Skills
- **WHEN** the user enters a name/description keyword or changes the visibility filter
- **THEN** the page SHALL display only matching Skills without modifying persisted Skill data

#### Scenario: Empty Skill list
- **WHEN** the list request succeeds with no accessible Skills
- **THEN** the page SHALL render an empty state with actions to create a template Skill or upload a ZIP archive

#### Scenario: List request fails
- **WHEN** loading the Skill list fails
- **THEN** the page SHALL show a user-readable error notification and SHALL keep a retry or refresh action available

### Requirement: Create a Skill from the frontend
The frontend SHALL provide a local template editor for creating a Skill. Opening the create route MUST NOT persist a Skill or upload objects; the frontend SHALL submit the complete edited file set only when the user explicitly saves.

#### Scenario: Open the local create editor
- **WHEN** the user opens `/skills/new`
- **THEN** the application SHALL render the Skill template file tree and editable `SKILL.md` without calling a persistence API

#### Scenario: Save an edited Skill draft
- **WHEN** the user edits the template files and selects save
- **THEN** the client SHALL submit the complete file set and visibility to the draft-create API, and after success SHALL navigate to `/skills/{skill_id}`

#### Scenario: Draft save is rejected
- **WHEN** the backend rejects the draft because of invalid frontmatter, paths, or content
- **THEN** the editor SHALL preserve all draft files and SHALL show the error without navigating or creating a fabricated Skill

### Requirement: Upload a Skill ZIP archive
The frontend SHALL provide a ZIP upload form using multipart form data with an archive file and private/public selection. The form SHALL communicate upload progress state and display backend validation errors.

#### Scenario: Upload a valid archive
- **WHEN** the user selects a ZIP archive and submits it with a visibility choice
- **THEN** the client SHALL send `archive` and `is_public` as multipart fields, refresh the list, and navigate to the returned Skill detail page

#### Scenario: Reject an invalid archive
- **WHEN** the backend rejects an archive because of missing `SKILL.md`, invalid metadata, unsafe paths, limits, or another validation error
- **THEN** the upload form SHALL show the error, remain usable, and SHALL NOT add a fabricated Skill to the list

### Requirement: View a Skill and its file manifest
The Skill detail page SHALL load the Skill metadata and file manifest through the existing detail API and SHALL render a navigable file tree. Selecting a file SHALL load its content through the authenticated file-read API.

#### Scenario: Open a Skill detail page
- **WHEN** the user opens `/skills/{skill_id}` for an accessible Skill
- **THEN** the page SHALL show the Skill metadata, visibility, status, file tree, and the first or selected file content

#### Scenario: Read a file
- **WHEN** the user selects a file in the tree
- **THEN** the client SHALL request the file by its relative path and render the returned content in the editor area

#### Scenario: Detail request is unauthorized or missing
- **WHEN** the detail or file request returns not found or unauthorized
- **THEN** the page SHALL show a user-readable error and SHALL NOT expose stale file content as if it were current

### Requirement: Edit Skill files as single-file operations
The detail page SHALL allow the owner to create and update files through the existing file PUT API, and SHALL allow deletion of files other than `SKILL.md` through the existing DELETE API. The editor SHALL use a Textarea in the initial implementation and SHALL track unsaved changes.

#### Scenario: Owner updates a file
- **WHEN** the owner changes file content and selects save
- **THEN** the client SHALL submit the relative path, content, and content type, show a saving state, refresh the manifest, and mark the file as saved after success

#### Scenario: Owner creates a file
- **WHEN** the owner enters a valid relative file path and content for a new file
- **THEN** the client SHALL call the file PUT API, add the file to the tree, and select the new file after success

#### Scenario: Owner deletes a non-required file
- **WHEN** the owner confirms deletion of a file other than `SKILL.md`
- **THEN** the client SHALL call the file DELETE API, remove the file from the tree, and clear or select another file

#### Scenario: Required file cannot be deleted
- **WHEN** the user views `SKILL.md`
- **THEN** the delete control SHALL be disabled or hidden and the UI SHALL explain that `SKILL.md` is required

#### Scenario: File operation fails
- **WHEN** save, create, or delete returns an API error
- **THEN** the editor SHALL preserve the user's current content or tree state and SHALL show the backend error without claiming success

### Requirement: Enforce owner and public read-only behavior in the UI
The frontend SHALL expose file editing, visibility changes, and Skill deletion only to the Skill owner while allowing non-owners to view public Skills in read-only mode. Backend authorization SHALL remain authoritative.

#### Scenario: Owner manages a Skill
- **WHEN** the current user owns the opened Skill
- **THEN** the UI SHALL enable file create/update/delete, visibility controls, and Skill deletion subject to confirmation

#### Scenario: Non-owner views a public Skill
- **WHEN** a non-owner opens an accessible public Skill
- **THEN** the UI SHALL allow metadata and file content viewing but SHALL render the editor and lifecycle controls read-only

#### Scenario: Backend rejects an owner operation
- **WHEN** an owner-only action returns unauthorized or conflict, including a referenced-Skill conflict
- **THEN** the UI SHALL show the response error and SHALL keep the current page state consistent with the last successful response

### Requirement: Manage Skill visibility and deletion with confirmation
The owner UI SHALL support switching private/public visibility and deleting a Skill with explicit confirmation. Successful deletion SHALL return to the list page; failed deletion SHALL preserve the detail page.

#### Scenario: Change visibility
- **WHEN** the owner confirms a visibility change
- **THEN** the client SHALL call the visibility API, refresh the Skill metadata, and show the new visibility state

#### Scenario: Delete an unreferenced Skill
- **WHEN** the owner confirms deletion and the backend accepts it
- **THEN** the client SHALL remove the Skill from the current view and navigate to `/skills`

#### Scenario: Delete or privatize a referenced Skill
- **WHEN** the backend returns a conflict because an Agent references the Skill
- **THEN** the client SHALL show the conflict message, SHALL NOT navigate away, and SHALL preserve the Skill view

### Requirement: Preserve unsaved edits and accessible feedback
The Skill UI SHALL show loading, saving, uploading, empty, and error states for asynchronous operations. The detail page SHALL identify unsaved file changes and SHALL warn before destructive navigation when the browser/router supports it.

#### Scenario: Navigate with unsaved content
- **WHEN** the user edits a file and attempts to leave before saving
- **THEN** the UI SHALL warn that changes are unsaved and SHALL allow the user to cancel navigation

#### Scenario: Complete an asynchronous operation
- **WHEN** list, upload, save, visibility, or delete operation completes successfully
- **THEN** the UI SHALL clear the corresponding loading state and show the updated result without duplicate submissions

