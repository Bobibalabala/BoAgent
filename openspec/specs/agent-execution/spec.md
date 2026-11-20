## Purpose

Define how execution assembles a selected Agent runtime with bounded workspace, Skill, tool, and MCP capabilities.
## Requirements
### Requirement: Assemble bound Skills independently from Session workspace
The execution module SHALL resolve and expose all bound Skill roots whenever `skills` is non-empty, regardless of `workspace_enabled`. It SHALL create an ordinary Session workspace root only when `workspace_enabled` is true. Both capabilities SHALL use the existing single filesystem tool set; Skill paths under `/skills/<skill_id>/` SHALL be read-only and ordinary workspace paths SHALL be writable only when the ordinary root is enabled.

#### Scenario: Assemble Skill-only Agent
- **WHEN** the selected spec has bound Skills and `workspace_enabled` is false
- **THEN** execution creates the existing filesystem tools with bound Skill read/list/search access and no ordinary writable Session root

#### Scenario: Assemble Agent with Skills and workspace
- **WHEN** the selected spec has bound Skills and `workspace_enabled` is true
- **THEN** execution creates the same filesystem tools with both Skill read-only routes and ordinary Session workspace read/write access

#### Scenario: Do not add duplicate Skill tools
- **WHEN** execution assembles an Agent with bound Skills
- **THEN** it adds no separate `read_skill_file` or `list_skills` tool and uses the existing filesystem tools for both namespaces

### Requirement: Inject a compact Skill catalog into Agent context
The execution context SHALL include one compact Skill catalog entry per bound Skill containing `skill_id`, `name`, `description`, and `instructions_file` equal to `/skills/<skill_id>/SKILL.md`. It SHALL instruct the Agent to read the entry file with the existing workspace file tool when the task is relevant and then load referenced files progressively. It SHALL explicitly prohibit `skills://` URIs, `skills__list`, `tools.skills__list`, guessed Skill IDs, and any unregistered external Skill tool. It MUST NOT inject the full `SKILL.md` or all package file paths by default.

#### Scenario: Provide an explicit Skill entry path
- **WHEN** an Agent spec contains a bound Skill with indexed metadata
- **THEN** the system prompt includes its ID, name, description, and `/skills/<skill_id>/SKILL.md` path

#### Scenario: Progressively load Skill content
- **WHEN** the Agent determines a Skill is relevant
- **THEN** the prompt directs it to use the existing workspace read file tool for `SKILL.md`, and any further reference files are read only when the instructions require them

#### Scenario: Reject external Skill discovery instructions
- **WHEN** the Agent spec contains a bound Skill
- **THEN** the prompt explicitly rejects `skills://`, `skills__list`, `tools.skills__list`, guessed paths, and unregistered external Skill tools

### Requirement: Execution SHALL assemble a runnable AgentRuntime from a selected spec
The execution module SHALL accept a caller-selected runtime spec source, create the configured chat model through AICore, resolve `agent_info.agent_type` through the AICore Agent Creator, and return an AgentRuntime-backed assembly. The assembly process SHALL NOT choose draft versus published, query business ORM records, or accept arbitrary client filesystem paths. When the spec contains a non-empty `mcps` array, execution SHALL asynchronously assemble each MCP runtime from the spec's self-contained MCP connection configuration, discover tools via the LangChain MCP adapter, filter them by the binding's `allowed_tools`, apply the configured `tool_namespace`, and pass the resulting LangChain tools to the Agent Creator alongside any builtin or HTTP tools. When the spec contains bound Skills, execution SHALL resolve only their already-materialized local directories and pass those authorized directories to the workspace runtime; it SHALL NOT download Skill files from S3 during a turn or expose the central Skill root. If an MCP runtime cannot be connected or its tools cannot be discovered, execution SHALL log the MCP failure, omit that MCP's tools for the current turn, and continue assembling the Agent with other available tools. MCP configuration and credential errors, invalid tool selections, missing Skill materializations, model construction errors, and Agent Creator errors SHALL retain stable failure semantics. When `mcps` is empty, execution SHALL use the synchronous assembly path without creating MCP objects.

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

#### Scenario: Assemble an Agent with materialized Skills
- **WHEN** the selected spec contains bound Skills and each referenced Skill has an authorized materialized local directory
- **THEN** execution passes only those Skill directories to the Agent workspace and the Agent can discover and read them through its filesystem tools without an S3 download

#### Scenario: Reject a missing Skill materialization
- **WHEN** the selected spec references a Skill whose authorized local directory is missing or invalid
- **THEN** execution fails with a stable runtime configuration error and does not expose the central Skill root or another Skill directory

### Requirement: Execution SHALL defer resource assembly until supported
For the first execution implementation, `tools` and `mcps` SHALL be validated as arrays and SHALL be empty unless their existing supported paths are enabled. Bound `skills` SHALL be accepted only when their local materializations have been resolved and passed as read-only workspace resources; execution SHALL reject malformed Skill bindings or unavailable materializations with a stable runtime configuration error. Execution SHALL pass an empty or configured tool collection to AgentRuntime construction and SHALL reject unsupported resource lists instead of silently dropping them.

#### Scenario: Assemble with no managed resources
- **WHEN** the selected spec contains empty `tools`, `mcps`, and `skills` arrays
- **THEN** execution constructs the AgentRuntime with no tools and does not create MCP or Skill objects

#### Scenario: Reject a configured tool before tool management exists
- **WHEN** the selected spec contains a non-empty `tools` array and no supported tool assembly path is available
- **THEN** execution fails with an explicit unsupported-resource error instead of silently dropping the tools

#### Scenario: Assemble with bound materialized Skills
- **WHEN** the selected spec contains valid Skill bindings and every referenced local materialization is available
- **THEN** execution constructs the AgentRuntime with those read-only Skill directories available through the workspace file operations

#### Scenario: Reject an unavailable bound Skill
- **WHEN** the selected spec contains a Skill binding whose local materialization is unavailable or malformed
- **THEN** execution fails with an explicit runtime configuration error instead of silently dropping the Skill
