## ADDED Requirements

### Requirement: Debug conversation SHALL expose current Session workspace files
The debug conversation SHALL list Agent-created ordinary files from the current authorized DebugSession workspace and SHALL allow owners to preview supported plain-text files (`text/plain`, `text/markdown`, `text/csv`) and supported raster images (`image/png`, `image/jpeg`, `image/webp`) or download other files. The file list SHALL refresh when a DebugSession is established and after each run reaches a terminal state. Debug files SHALL NOT be persisted to SQL or restored through published Session management. User-uploaded message attachments and `/skills/` files SHALL NOT appear in this list.

#### Scenario: Show files created during a debug run
- **WHEN** an Agent creates or modifies ordinary workspace files and the debug run reaches a terminal state
- **THEN** the debug workspace view refreshes and lists those files with relative path and safe metadata

#### Scenario: Preview or download a debug workspace file
- **WHEN** the owner selects a supported text or raster image file in the current debug Session
- **THEN** the UI reads it through the authenticated workspace content endpoint and renders supported content inertly, while other file types are downloaded

#### Scenario: Isolate files after starting a new debug Session
- **WHEN** the owner resets the debug conversation and a new DebugSession is established
- **THEN** the workspace view lists only files for the new server-issued DebugSession

#### Scenario: Do not restore debug files from published history
- **WHEN** the owner opens published Session management after a debug run
- **THEN** the published history does not list the debug workspace files
