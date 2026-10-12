## MODIFIED Requirements

### Requirement: Execution SHALL assemble a runnable AgentRuntime from a selected spec
The execution module SHALL accept a caller-selected runtime spec source, create the configured chat model through AICore, resolve `agent_info.agent_type` through the AICore Agent Creator, and return an AgentRuntime-backed assembly. The assembly process SHALL NOT choose draft versus published, query business ORM records, or accept arbitrary client filesystem paths. When the spec contains a non-empty `mcps` array, execution SHALL asynchronously assemble each MCP runtime from the spec's self-contained MCP connection configuration, discover tools via the LangChain MCP adapter, filter them by the binding's `allowed_tools`, apply the configured `tool_namespace`, and pass the resulting LangChain tools to the Agent Creator alongside any builtin or HTTP tools. When `mcps` is empty, execution SHALL use the synchronous assembly path without creating MCP objects.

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
- **WHEN** the selected spec has a non-empty `mcps` array where each item carries self-contained connection configuration and an `allowed_tools` binding
- **THEN** execution builds an MCP runtime per item, discovers the MCP Server's tools, filters to the allowed original names, applies the `tool_namespace` prefix, and constructs the AgentRuntime with those LangChain tools bound

#### Scenario: Assemble an Agent without MCP resources
- **WHEN** the selected spec has an empty `mcps` array
- **THEN** execution uses the synchronous assembly path, constructs the AgentRuntime with no MCP tools, and creates no MCP runtime objects

#### Scenario: Reject unsupported skills
- **WHEN** the selected spec contains a non-empty `skills` array
- **THEN** execution fails with a stable unsupported-resource error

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

## ADDED Requirements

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
