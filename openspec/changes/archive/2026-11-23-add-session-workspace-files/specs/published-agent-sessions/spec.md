## ADDED Requirements

### Requirement: Published conversation and Session detail SHALL expose workspace files
The published conversation and active Session detail SHALL list ordinary files from the current Session workspace and SHALL allow owners to preview supported plain-text files (`text/plain`, `text/markdown`, `text/csv`) and supported raster images (`image/png`, `image/jpeg`, `image/webp`) or download other files. The workspace file list and contents SHALL remain filesystem-backed and SHALL NOT be copied into SQL Turn history. User-uploaded message attachments SHALL remain separate from workspace files.

#### Scenario: Refresh files after a published turn
- **WHEN** a published turn creates or modifies workspace files and reaches a terminal state
- **THEN** the conversation workspace view refreshes and displays the current Session files

#### Scenario: Reopen files from Session management
- **WHEN** the owner opens an active published Session detail after navigating away or reloading the page
- **THEN** the detail view lists the same Session workspace files and allows supported preview or download

#### Scenario: Keep workspace data out of SQL history
- **WHEN** a published turn creates or modifies workspace files
- **THEN** the system does not store workspace file contents or duplicate file listings in Session/Turn database records

#### Scenario: Reject workspace access to another owner's Session
- **WHEN** a caller requests a workspace list or file content for a Session they do not own or that has been soft-deleted
- **THEN** the system rejects access without revealing workspace contents or filesystem details
