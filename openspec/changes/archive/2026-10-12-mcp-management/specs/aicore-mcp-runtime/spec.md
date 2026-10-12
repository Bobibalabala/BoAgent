## MODIFIED Requirements

### Requirement: Runtime filters tools by Agent binding allowlist
The runtime SHALL provide an asynchronous executable-tool interface accepting `allowed_tools` as a collection of original MCP tool names. A collection containing exactly `'*'` SHALL expose all tools discovered from the MCP Server, an empty collection SHALL expose no tools, and a collection of concrete names SHALL expose only exact name matches. `'*'` SHALL NOT be combined with concrete names. A configured concrete name that is not advertised by the MCP Server SHALL cause a stable configuration error.

#### Scenario: Wildcard exposes all tools
- **WHEN** `allowed_tools` is `['*']` and the MCP Server advertises multiple tools
- **THEN** the runtime returns executable LangChain tools for every discovered MCP tool

#### Scenario: Allowlist exposes selected tools
- **WHEN** `allowed_tools` contains exact names of a subset of discovered tools
- **THEN** the runtime returns executable LangChain tools only for that subset

#### Scenario: Empty allowlist exposes no tools
- **WHEN** `allowed_tools` is an empty collection
- **THEN** the runtime returns an empty tool list without invoking any MCP tool

#### Scenario: Reject mixed wildcard allowlist
- **WHEN** `allowed_tools` contains `'*'` together with a concrete tool name
- **THEN** the runtime raises a stable MCP tool selection or configuration error

#### Scenario: Unknown allowlist name fails
- **WHEN** `allowed_tools` contains a concrete name absent from the discovered catalog
- **THEN** the runtime raises a stable MCP tool selection error naming the missing tool

### Requirement: Runtime applies stable tool namespace
The runtime SHALL apply the configured `tool_namespace` after wildcard or concrete allowlist filtering. If the namespace is absent, each executable tool SHALL retain its original name; if present, each name SHALL be formed as `{tool_namespace}_{original_name}`. The runtime SHALL validate generated names and SHALL not dynamically regenerate a namespace during execution.

#### Scenario: Preserve names without namespace
- **WHEN** a selected MCP tool is named `search` and `tool_namespace` is absent
- **THEN** the executable LangChain tool is named `search`

#### Scenario: Prefix names with namespace
- **WHEN** a selected MCP tool is named `search` and `tool_namespace` is `code_a1b2c3d4`
- **THEN** the executable LangChain tool is named `code_a1b2c3d4_search`

#### Scenario: Reject invalid generated name
- **WHEN** the namespace and an advertised tool name produce a name that violates the supported tool-name format
- **THEN** the runtime raises a stable MCP tool conversion error before returning executable tools

## ADDED Requirements

### Requirement: Runtime honors MCP connection timeout
The runtime factory SHALL pass the configured positive timeout to the underlying FastMCP client or transport for remote connection and discovery operations, and SHALL reject non-positive timeout configuration before creating a client.

#### Scenario: Apply configured timeout
- **WHEN** a caller creates an MCP runtime with a positive timeout
- **THEN** the underlying client or transport is configured with that timeout

#### Scenario: Reject invalid timeout
- **WHEN** a caller creates an MCP runtime with a zero or negative timeout
- **THEN** the factory raises a stable MCP configuration error without opening a connection
