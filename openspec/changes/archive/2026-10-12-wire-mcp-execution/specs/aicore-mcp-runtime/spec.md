## MODIFIED Requirements

### Requirement: Runtime filters tools by Agent binding allowlist
The runtime SHALL provide an asynchronous executable-tool interface accepting `allowed_tools` as a collection of original MCP tool names. A collection containing exactly `'*'` SHALL expose all tools discovered from the MCP Server, an empty collection SHALL expose no tools, and a collection of concrete names SHALL expose only exact name matches. `'*'` SHALL NOT be combined with concrete names. A configured concrete name that is not advertised by the MCP Server SHALL cause a stable configuration error. When the runtime is constructed during turn materialization, discovery SHALL occur via the LangChain MCP adapter's tool-listing capability to produce executable LangChain `BaseTool` instances; the runtime SHALL NOT perform an additional validation-only discovery pass beyond the tool listing required to materialize tools.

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

#### Scenario: Tools materialized via LangChain adapter during assembly
- **WHEN** the assembler builds an MCP runtime during turn materialization
- **THEN** tool discovery is performed through the LangChain MCP adapter's `list_tools` capability and the returned objects are LangChain `BaseTool` instances bindable to the Agent Creator

### Requirement: MCP runtime accepts explicit connection configuration
The AICore MCP factory SHALL create an MCP runtime from caller-provided explicit configuration without receiving a prebuilt MCP client, adapter, or opaque target. The configuration SHALL include an opaque MCP identifier, a supported transport discriminator, transport-specific connection fields, ordinary connection headers where supported, and an optional stable `tool_namespace`. Execution-time authentication SHALL be supplied to the factory separately by decrypting an encrypted direct credential stored in the spec's `config.auth_config` under one of `token`, `api_key`, `secret`, or `password`; the factory SHALL NOT accept or resolve an `auth_ref` reference-name form, and the persisted configuration SHALL NOT contain plaintext credentials or reference names. Authentication SHALL NOT be part of the persisted configuration or safe diagnostic representation.

#### Scenario: Create runtime from SSE configuration
- **WHEN** the caller provides an MCP identifier, `sse` transport, and URL
- **THEN** the factory constructs the underlying SSE transport and client internally without querying `boagent.modules.*`

#### Scenario: Create runtime from stdio configuration
- **WHEN** the caller provides a `stdio` transport, command, and arguments
- **THEN** the factory constructs the underlying stdio transport and client internally

#### Scenario: Inject execution-time authentication from encrypted direct credential
- **WHEN** the assembler decrypts an encrypted direct credential from `config.auth_config` and supplies it while creating an HTTP-based runtime
- **THEN** the factory passes it to the underlying transport without exposing it through `MCPConfig.safe_repr()`

#### Scenario: Reject reference-name credential form
- **WHEN** the spec's MCP `config.auth_config` carries only a `token_ref` or `api_key_ref` reference name instead of an encrypted direct credential
- **THEN** the assembler raises a stable configuration error rather than attempting to treat the reference name as ciphertext

#### Scenario: Reject incomplete connection configuration
- **WHEN** the caller provides a configuration missing required transport-specific connection data or combines fields from incompatible transports
- **THEN** the factory raises a stable AICore MCP configuration error before Agent assembly
