# agent-execution Specification

## Purpose
TBD
## Requirements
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

### Requirement: AgentRuntime SHALL provide a framework-independent execution protocol
AICore SHALL expose an AgentRuntime protocol that supports asynchronous complete invocation and asynchronous streaming of normalized runtime events. Execution SHALL consume this protocol rather than concrete LangChain, LangGraph, or DeepAgents objects.

#### Scenario: Invoke an assembled runtime
- **WHEN** execution supplies an ordered platform message sequence to AgentRuntime
- **THEN** AgentRuntime returns a normalized complete result without requiring execution to know the underlying framework type

#### Scenario: Stream an assembled runtime
- **WHEN** execution supplies an ordered platform message sequence to AgentRuntime streaming
- **THEN** AgentRuntime yields normalized runtime events that can represent AI content, usage, tool calls, tool results, completion, failure, and cancellation

#### Scenario: Creator failure is normalized
- **WHEN** the selected AICore Creator fails while constructing the runtime
- **THEN** execution receives a stable initialization error whose public message does not contain credentials or raw sensitive provider data

### Requirement: Execution SHALL isolate model credential handling at assembly
Execution SHALL map runtime spec model fields to AICore ModelConfig, decrypt an encrypted `model.api_key` only for model construction, and never expose the plaintext or ciphertext through runtime events, logs, public errors, or API responses.

#### Scenario: Create a model from encrypted credentials
- **WHEN** a valid spec contains an encrypted API key and complete chat model configuration
- **THEN** execution decrypts it once for the AICore model credential and does not pass the ciphertext as the model credential

#### Scenario: Reject invalid encrypted credentials
- **WHEN** the model API key cannot be decrypted
- **THEN** execution fails before Agent construction with a redacted configuration error

#### Scenario: Preserve model connection configuration
- **WHEN** a spec contains provider, model kind, primary model, base URL, and model configuration
- **THEN** execution maps those values to the corresponding AICore ModelConfig fields without arbitrary unknown-field passthrough

### Requirement: Execution SHALL defer resource assembly until supported
For the first execution implementation, `tools`, `mcps`, and `skills` SHALL be validated as arrays and SHALL be empty. Execution SHALL pass an empty tool collection to AgentRuntime construction and SHALL reject non-empty resource lists with a stable unsupported-resource error.

#### Scenario: Assemble with no managed resources
- **WHEN** the selected spec contains empty `tools`, `mcps`, and `skills` arrays
- **THEN** execution constructs the AgentRuntime with no tools and does not create MCP or Skill objects

#### Scenario: Reject a configured tool before tool management exists
- **WHEN** the selected spec contains a non-empty `tools` array
- **THEN** execution fails with an explicit unsupported-resource error instead of silently dropping the tools

### Requirement: Context management SHALL organize messages before Agent invocation
Execution SHALL build an ordered platform message sequence before calling AgentRuntime. Prompt configuration, future history and memory sources, and the current human input SHALL be context inputs and SHALL NOT be Agent construction options. The first implementation SHALL include configured prompt messages and the current human message while leaving history and memory empty.

#### Scenario: Build context with configured prompts
- **WHEN** a spec contains system or developer prompt content and a caller submits a user message
- **THEN** the context manager places the configured prompt messages before the current human message

#### Scenario: Omit empty prompt messages
- **WHEN** one or more configured prompt values are null or blank
- **THEN** the context manager omits those empty messages and still appends the current human message

#### Scenario: Agent construction does not receive prompt
- **WHEN** execution assembles an Agent and later builds a turn context
- **THEN** prompt content is supplied through the AgentRuntime message sequence and is not passed as an Agent Creator construction option

### Requirement: Execution SHALL close MCP runtime resources after every turn
Execution SHALL release all MCP client sessions, transports, HTTP resources, and local processes created during a turn's assembly, regardless of whether the turn completed successfully, failed, or was cancelled. The HTTP execution entrypoint SHALL assemble via the asynchronous assembly path and SHALL invoke the assembly's close operation in a `finally` block covering the entire turn execution.

#### Scenario: Close MCP runtimes after a successful turn
- **WHEN** a turn with bound MCP tools completes normally
- **THEN** execution closes every MCP runtime created for that turn after streaming finishes

#### Scenario: Close MCP runtimes after a failed turn
- **WHEN** a turn with bound MCP tools raises an exception during streaming or tool invocation
- **THEN** execution still closes every MCP runtime in the cleanup path before propagating the failure as a stable turn failure event

#### Scenario: Turn without MCP needs no close
- **WHEN** a turn assembles an Agent with no MCP resources
- **THEN** the assembly's close operation is a no-op and execution proceeds without MCP-specific cleanup

### Requirement: TurnService SHALL expose asynchronous execution entrypoints with stable naming
The execution application service SHALL expose `astream` and `ainvoke` as asynchronous methods that assemble the Agent via the asynchronous assembly path and drive the AgentRuntime streaming or complete invocation. These methods SHALL be named with the `a` prefix to align with the `aassemble` convention. A synchronous `assemble` helper that constructs only the model and non-MCP tools SHALL be retained for reuse by the asynchronous path and by callers that have already resolved resources. The service SHALL NOT expose a synchronous blocking execution method that runs an AgentRuntime to completion.

#### Scenario: Stream a turn asynchronously
- **WHEN** a caller invokes `astream` with a spec path, message, session, and mode
- **THEN** the service assembles via the asynchronous path, streams runtime events, and closes MCP resources on completion or failure

#### Scenario: Invoke a turn asynchronously
- **WHEN** a caller invokes `ainvoke` with a spec path, message, and session
- **THEN** the service assembles via the asynchronous path, returns the complete result, and closes MCP resources

#### Scenario: HTTP execution uses the asynchronous assembly path
- **WHEN** the HTTP turn entrypoint processes a debug or stream request
- **THEN** it calls the asynchronous assembly method and closes the resulting assembly in a finally block, regardless of whether the public service methods are called directly

