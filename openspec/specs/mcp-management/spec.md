# mcp-management Specification

## Purpose
TBD - created by archiving change mcp-management. Update Purpose after archive.
## Requirements
### Requirement: MCP directory stores one reconstructable connection configuration
The MCP management module SHALL persist each non-deleted MCP in one `boagent_mcps` table with an ID, unique display name, unique `tool_namespace`, supported transport, transport-specific connection fields, authentication configuration or encrypted credential, timeout, enabled state, audit timestamps, and optional redacted latest-discovery summary. It SHALL NOT persist a separate MCP tool directory. `tool_namespace` SHALL match `^[A-Za-z_][A-Za-z0-9_]*$`; a created MCP without an explicit namespace SHALL receive a unique `code_<8-character-no-hyphen-string>` value.

#### Scenario: Create remote MCP with generated namespace
- **WHEN** an authorized administrator creates a Streamable HTTP MCP without `tool_namespace`
- **THEN** the system stores one MCP row with a generated namespace matching the required format, a valid remote URL, enabled state, and no plaintext credential in the row or response

#### Scenario: Preserve explicit namespace
- **WHEN** an administrator creates or updates an MCP with a valid unique `tool_namespace`
- **THEN** the system stores and returns that namespace without regenerating it

#### Scenario: Reject duplicate or invalid namespace
- **WHEN** an administrator submits a namespace containing unsupported characters, starting with a digit, or already used by another non-deleted MCP
- **THEN** the system rejects the request before persistence with a stable validation or conflict error

#### Scenario: Reject incompatible transport fields
- **WHEN** an MCP request mixes remote URL fields with STDIO command fields or omits the required fields for its transport
- **THEN** the system rejects the request before persistence

### Requirement: MCP management exposes authenticated CRUD and discovery actions
The system SHALL expose authenticated REST operations for MCP list, create, detail, update, soft delete, enable/disable, and an action that connects to the configured Server and returns a redacted live tool catalog. The discovery action SHALL not create or update a persisted tool-directory table and SHALL return original MCP tool names, descriptions, input schemas, duration, and safe capability or server metadata when available.

#### Scenario: Discover tools for Agent selection
- **WHEN** an authorized Agent editor requests discovery for an enabled MCP
- **THEN** the system connects using the saved configuration and returns the currently advertised tools using their original names without namespace prefixes

#### Scenario: Discovery failure is safe
- **WHEN** an MCP cannot be connected to or its tools cannot be listed within the configured timeout
- **THEN** the action returns a stable failure response without stack traces, credentials, raw authorization headers, or a partial catalog

#### Scenario: No tool catalog persistence
- **WHEN** discovery succeeds
- **THEN** the system may update a redacted latest-discovery summary in the MCP row but does not create or update a separate MCP tool row

#### Scenario: Soft-deleted MCP is inaccessible
- **WHEN** a caller requests detail, discovery, or binding for a soft-deleted MCP
- **THEN** the system returns not-found or an equivalent stable resource error

### Requirement: MCP credentials and remote endpoints are protected
The MCP module SHALL encrypt persisted secrets or store only credential references, SHALL mask configured secrets in responses and diagnostics, SHALL validate remote endpoints against SSRF protections, and SHALL use TLS verification by default. STDIO configuration SHALL be restricted to the configured administrative policy and SHALL enforce command, argument, environment, working-directory, timeout, and process cleanup controls.

#### Scenario: Return credential state without secret
- **WHEN** an administrator reads an MCP detail containing a configured bearer or API credential
- **THEN** the response indicates that a credential is configured without returning its plaintext value

#### Scenario: Reject unsafe remote endpoint
- **WHEN** a caller creates or updates an MCP URL targeting localhost, loopback, link-local, private, or otherwise disallowed address space
- **THEN** the system rejects the configuration before attempting an outbound connection

#### Scenario: Restrict STDIO access
- **WHEN** a caller attempts to create a STDIO MCP outside the allowed administrator or executable policy
- **THEN** the system rejects the request and does not start a process

