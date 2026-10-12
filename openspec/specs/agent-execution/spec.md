# agent-execution Specification

## Purpose
TBD

## Requirements

### Requirement: Execution SHALL assemble a runnable AgentRuntime from a selected spec
The execution module SHALL accept a caller-selected runtime spec source, create the configured chat model through AICore, resolve `agent_info.agent_type` through the AICore Agent Creator, and return an AgentRuntime-backed assembly. The assembly process SHALL NOT choose draft versus published, query business ORM records, or accept arbitrary client filesystem paths.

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
