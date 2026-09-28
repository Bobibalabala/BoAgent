## ADDED Requirements

### Requirement: MCP runtime accepts explicit connection configuration
The AICore MCP factory SHALL create an MCP runtime from caller-provided explicit configuration without receiving a prebuilt MCP client, adapter, or opaque target. The configuration SHALL include an opaque MCP identifier, a supported transport discriminator, transport-specific connection fields, ordinary connection headers where supported, and an optional stable `tool_namespace`. Execution-time authentication MAY be supplied to the factory separately and SHALL NOT be part of the persisted configuration or safe diagnostic representation.

#### Scenario: Create runtime from SSE configuration
- **WHEN** the caller provides an MCP identifier, `sse` transport, and URL
- **THEN** the factory constructs the underlying SSE transport and client internally without querying `boagent.modules.*`

#### Scenario: Create runtime from stdio configuration
- **WHEN** the caller provides a `stdio` transport, command, and arguments
- **THEN** the factory constructs the underlying stdio transport and client internally

#### Scenario: Inject execution-time authentication
- **WHEN** the caller supplies an authentication dependency separately while creating an HTTP-based runtime
- **THEN** the factory passes it to the underlying transport without exposing it through `MCPConfig.safe_repr()`

#### Scenario: Reject incomplete connection configuration
- **WHEN** the caller provides a configuration missing required transport-specific connection data or combines fields from incompatible transports
- **THEN** the factory raises a stable AICore MCP configuration error before Agent assembly

### Requirement: Runtime exposes the complete MCP tool catalog
The MCP runtime SHALL provide an asynchronous catalog interface that discovers all tools advertised by the MCP Server and returns their original names, descriptions, and input schemas without applying an Agent binding allowlist.

#### Scenario: Discover complete catalog
- **WHEN** the MCP Server advertises multiple tools and the caller requests the catalog
- **THEN** the runtime returns a descriptor for every advertised tool using the server's original tool name

#### Scenario: Propagate discovery failure
- **WHEN** the MCP Server cannot be connected to or its tool catalog cannot be discovered
- **THEN** the runtime raises a stable MCP connection or discovery error and does not return a partial catalog

### Requirement: Runtime filters tools by Agent binding allowlist
The runtime SHALL provide an asynchronous executable-tool interface accepting `allowed_tools` as a collection of original MCP tool names or `None`. `None` SHALL expose all discovered tools, an empty collection SHALL expose no tools, and a non-empty collection SHALL expose only exact name matches. A configured name that is not advertised by the MCP Server SHALL cause a stable configuration error.

#### Scenario: Default exposes all tools
- **WHEN** `allowed_tools` is `None`
- **THEN** the runtime returns executable LangChain tools for every discovered MCP tool

#### Scenario: Allowlist exposes selected tools
- **WHEN** `allowed_tools` contains exact names of a subset of discovered tools
- **THEN** the runtime returns executable LangChain tools only for that subset

#### Scenario: Empty allowlist exposes no tools
- **WHEN** `allowed_tools` is an empty collection
- **THEN** the runtime returns an empty tool list without invoking any MCP tool

#### Scenario: Unknown allowlist name fails
- **WHEN** `allowed_tools` contains a name absent from the discovered catalog
- **THEN** the runtime raises a stable MCP tool selection error naming the missing tool

### Requirement: Runtime applies stable tool namespace
The runtime SHALL apply the configured `tool_namespace` after allowlist filtering. If the namespace is absent, each executable tool SHALL retain its original name; if present, each name SHALL be formed as `{tool_namespace}_{original_name}`. The runtime SHALL validate generated names and SHALL not dynamically regenerate a namespace during execution.

#### Scenario: Preserve names without namespace
- **WHEN** a selected MCP tool is named `search` and `tool_namespace` is absent
- **THEN** the executable LangChain tool is named `search`

#### Scenario: Prefix names with namespace
- **WHEN** a selected MCP tool is named `search` and `tool_namespace` is `docs`
- **THEN** the executable LangChain tool is named `docs_search`

#### Scenario: Reject invalid generated name
- **WHEN** the namespace and original name produce a name that violates the supported tool-name format
- **THEN** the runtime raises a stable MCP tool conversion error before returning executable tools

### Requirement: Runtime returns executable LangChain tools
The executable-tool interface SHALL return LangChain `BaseTool` instances whose invocation calls the corresponding MCP Server tool and whose input schema and description remain available to the Agent Builder.

#### Scenario: Agent can invoke converted tool
- **WHEN** an Agent Builder binds a returned tool and the Agent execution loop invokes it with valid arguments
- **THEN** the tool calls the corresponding MCP Server tool and returns its result through the LangChain tool protocol

#### Scenario: MCP execution error is surfaced
- **WHEN** the MCP Server reports an execution error for a converted tool
- **THEN** the runtime preserves the error according to the configured LangChain/MCP adapter behavior rather than silently returning a successful result

### Requirement: Runtime releases MCP resources asynchronously
The MCP runtime SHALL expose an asynchronous close operation and SHALL release MCP client sessions, transports, HTTP resources, or local processes owned by the runtime. Callers SHALL be able to close the runtime after Agent execution even when discovery or tool execution fails.

#### Scenario: Close after successful execution
- **WHEN** the caller closes the runtime after tool discovery and Agent execution
- **THEN** all resources owned by the runtime are released

#### Scenario: Close after failure
- **WHEN** discovery or Agent execution raises an exception and the caller closes the runtime in cleanup
- **THEN** resource release is attempted without hiding the original execution failure
