# Session Workspace Files Specification

## Purpose
Define secure listing, preview, and download of Agent-created files stored in Session workspaces.

## Requirements

### Requirement: Session workspace files SHALL be safely listed and retrieved
The system SHALL expose the ordinary files in an authorized Agent Session workspace through authenticated list and content operations. Results SHALL use workspace-relative paths and safe display metadata only; the system MUST NOT expose host filesystem paths, internal storage keys, or files from another Session. Requests SHALL reject path traversal, symlink escape, directory content reads, and unsupported operations. User-uploaded message attachments and the read-only `/skills/` namespace SHALL NOT be included.

#### Scenario: List files for an existing workspace
- **WHEN** an authorized owner requests files for their debug or published Session
- **THEN** the system returns the ordinary Agent-created workspace files with relative path, filename, size, media type, and modification time, without creating a missing workspace

#### Scenario: Return an empty list for a workspace without files
- **WHEN** an authorized owner requests files for a Session whose workspace directory does not exist or contains no ordinary files
- **THEN** the system returns an empty file list

#### Scenario: Reject path traversal and symlink escape
- **WHEN** a caller requests content using a path that escapes the Session workspace directly or through a symlink
- **THEN** the system rejects the request without reading or disclosing content outside the workspace

#### Scenario: Reject directories and missing files as content
- **WHEN** a caller requests content for a directory or nonexistent relative path
- **THEN** the system returns a not-found response without exposing filesystem details

#### Scenario: Exclude user-uploaded attachments and Skills
- **WHEN** a Session has user-uploaded attachments or Agent Skills alongside workspace files
- **THEN** the workspace file list includes only ordinary Agent workspace files and does not expose attachment objects or `/skills/` files

### Requirement: Workspace file access SHALL enforce Session ownership
Every list and file-content request SHALL authenticate the caller and validate ownership of the Agent and Session according to the conversation mode. Debug access SHALL validate the live server-issued DebugSession owner and Agent association. Published access SHALL validate an active persisted Session owner and Agent association. Unauthorized and nonexistent resources SHALL NOT be distinguishable through response details.

#### Scenario: Reject another owner's workspace request
- **WHEN** a caller requests a file list or content for a Session owned by another user
- **THEN** the system rejects the request without revealing whether the Session or file exists

#### Scenario: Reject mismatched Agent and Session
- **WHEN** a caller combines an Agent identifier with a Session belonging to a different Agent
- **THEN** the system rejects the request and does not access either workspace

#### Scenario: Reject expired or reset debug Session
- **WHEN** a caller requests workspace files for a debug session no longer present in authorized debug state
- **THEN** the system rejects the request even if files remain on disk

#### Scenario: Reject soft-deleted published Session
- **WHEN** a caller requests workspace files for a soft-deleted published Session
- **THEN** the system rejects the request and does not expose its files

### Requirement: Workspace files SHALL support safe preview and download
The system SHALL provide authenticated content retrieval for a listed file. The frontend SHALL preview supported plain-text files (`text/plain`, `text/markdown`, `text/csv`) and supported raster image files (`image/png`, `image/jpeg`, `image/webp`), and SHALL allow downloading other ordinary files. Responses MUST use safe server-controlled content headers; HTML, SVG, and other active content MUST NOT execute inline. The browser SHALL receive no permanent public URL or absolute filesystem path.

#### Scenario: Preview a supported text file
- **WHEN** the owner selects a supported UTF-8 text file
- **THEN** the UI displays its content as inert text in a bounded preview without executing markup

#### Scenario: Preview a supported raster image
- **WHEN** the owner selects an allowed raster image
- **THEN** the UI displays the image through the authenticated content route with safe response headers

#### Scenario: Download an unsupported preview type
- **WHEN** the owner selects an ordinary file type that is not supported for inline preview
- **THEN** the UI offers an authenticated download with a safe filename and does not render the file as active content

### Requirement: Debug conversation SHALL show current Session workspace files
The Agent editor debug conversation SHALL show, preview, and download files from its current debug Session workspace. The debug file list SHALL refresh when a debug Session is established and after each run reaches a terminal state. Debug workspace files SHALL NOT be persisted to SQL or restored through the published session-management history. No debug workspace cleanup behavior is introduced by this capability.

#### Scenario: Show debug files after an Agent creates them
- **WHEN** a debug turn creates or modifies files and reaches a terminal state
- **THEN** the debug workspace panel refreshes and displays the current Session workspace file list

#### Scenario: Keep debug files scoped to the active debug Session
- **WHEN** the user starts a new debug Session
- **THEN** the debug workspace shows only files in the new server-issued Session and does not list files from the prior Session

#### Scenario: Do not restore debug files from session management
- **WHEN** the user opens published session management after a debug run
- **THEN** no debug workspace files are exposed through published Session history

### Requirement: Published conversation and session detail SHALL show Session workspace files
The published Agent conversation SHALL show, preview, and download the current published Session workspace files. The owner SHALL also be able to access the same files from that published Session's detail in session management, including after navigation or reload, while the persisted Session remains active. Workspace files SHALL remain filesystem-backed and SHALL NOT be copied into SQL history.

#### Scenario: Show files in the active published conversation
- **WHEN** a published turn creates or modifies workspace files and reaches a terminal state
- **THEN** the conversation workspace refreshes and displays files for that published Session

#### Scenario: Reopen workspace files from session detail
- **WHEN** the owner opens an active published Session detail after leaving or reloading the conversation page
- **THEN** the detail view lists and allows preview/download of files from that Session workspace

#### Scenario: Keep workspace files out of Turn persistence
- **WHEN** a published turn creates or modifies workspace files
- **THEN** SQL Turn query, answer, and attachment snapshots do not store workspace file contents or duplicate workspace file listings
