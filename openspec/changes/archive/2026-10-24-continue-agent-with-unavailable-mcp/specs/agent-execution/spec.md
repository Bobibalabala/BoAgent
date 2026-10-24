## MODIFIED Requirements

### Requirement: Execution SHALL assemble a runnable AgentRuntime from a selected spec
The execution module SHALL accept a caller-selected runtime spec source, create the configured chat model through AICore, resolve `agent_info.agent_type` through the AICore Agent Creator, and return an AgentRuntime-backed assembly. The assembly process SHALL NOT choose draft versus published, query business ORM records, or accept arbitrary client filesystem paths. When the spec contains a non-empty `mcps` array, execution SHALL asynchronously assemble each MCP runtime from the spec's self-contained MCP connection configuration, discover tools via the LangChain MCP adapter, filter them by the binding's `allowed_tools`, apply the configured `tool_namespace`, and pass the resulting LangChain tools to the Agent Creator alongside any builtin or HTTP tools. If an MCP runtime cannot be connected or its tools cannot be discovered, execution SHALL log the MCP failure, omit that MCP's tools for the current turn, and continue assembling the Agent with other available tools. MCP configuration and credential errors, invalid tool selections, model construction errors, and Agent Creator errors SHALL retain their existing failure semantics. When `mcps` is empty, execution SHALL use the synchronous assembly path without creating MCP objects.

#### Scenario: Assemble a React runtime from a selected spec
- **WHEN** execution receives a valid spec with a chat model and `agent_info.agent_type` equal to `react`
- **THEN** it creates the model through AICore, obtains the React Creator, and returns an executable AgentRuntime assembly

#### Scenario: Assemble a Planning runtime from a selected spec
- **WHEN** execution receives a valid spec with a chat model and `agent_info.agent_type` equal to `planning`
- **THEN** it creates the model through AICore, obtains the Planning Creator, and returns an executable AgentRuntime assembly

#### Scenario: Reject an embedding model for Agent execution
- **WHEN** the selected spec has `model.model_kind` equal to `embedding`
- **THEN** execution fails with a stable configuration error before invoking the Agent Creator

#### Scenario: Reject a missing runtime model
- **WHEN** the selected spec has null or missing model identity fields
- **THEN** execution fails with a stable configuration error and does not invoke the Agent Creator

#### Scenario: Preserve spec source selection outside assembly
- **WHEN** an upper layer supplies either a draft or published spec path to execution
- **THEN** the same assembly and execution logic processes the selected path without inferring or changing its version

#### Scenario: Assemble an Agent with MCP tools
- **WHEN** the selected spec has a non-empty `mcps` array where each item carries self-contained connection configuration and an `allowed_tools` binding, and the MCP servers are available
- **THEN** execution builds an MCP runtime per item, discovers the MCP Server's tools, filters to the allowed original names, applies the `tool_namespace` prefix, and constructs the AgentRuntime with those LangChain tools bound

#### Scenario: Continue when an MCP server is unavailable
- **WHEN** connecting to an MCP server or discovering its tools fails during Agent assembly
- **THEN** execution logs the MCP failure, excludes that MCP's tools, and constructs the AgentRuntime with the model and all other available tools

#### Scenario: Continue with remaining MCP servers
- **WHEN** one MCP server fails but another configured MCP server is available
- **THEN** execution excludes tools from the failed server and binds the available server's filtered and namespaced tools

#### Scenario: Close an unavailable MCP runtime
- **WHEN** an MCP runtime fails during connection or tool discovery
- **THEN** execution closes that runtime before continuing assembly

#### Scenario: Preserve failure for invalid MCP configuration
- **WHEN** an MCP configuration is invalid or its credentials cannot be resolved
- **THEN** execution fails with the existing stable configuration error rather than silently skipping the MCP

#### Scenario: Preserve failure for invalid MCP tool selection
- **WHEN** an available MCP server does not provide a tool required by its `allowed_tools` binding
- **THEN** execution fails with the existing tool selection error

#### Scenario: Assemble an Agent without MCP resources
- **WHEN** the selected spec has an empty `mcps` array
- **THEN** execution uses the synchronous assembly path, constructs the AgentRuntime with no MCP tools, and creates no MCP runtime objects

#### Scenario: Reject unsupported skills
- **WHEN** the selected spec contains a non-empty `skills` array
- **THEN** execution fails with a stable unsupported-resource error

