## MODIFIED Requirements

### Requirement: Agent Creator constructs the selected Agent

The system SHALL expose a unified `get_creator(agent_type)` entry point that returns a callable. Invoking the callable with an already-created model, tools, and creation options SHALL construct the selected framework Agent and return an object implementing the framework-independent `AgentRuntime` protocol. `AgentRuntime` SHALL provide asynchronous complete invocation and asynchronous streaming of normalized runtime events, while hiding LangChain, LangGraph, and DeepAgents concrete types from callers.

#### Scenario: Create a React AgentRuntime
- **WHEN** a caller obtains the `react` Creator and invokes it with a model and tools
- **THEN** the Creator SHALL call the configured LangChain `create_agent` factory, adapt the result to `AgentRuntime`, and return it

#### Scenario: Create a Planning AgentRuntime
- **WHEN** a caller obtains the `planning` Creator and invokes it with a model and tools
- **THEN** the Creator SHALL call the configured DeepAgents `create_deep_agent` factory, adapt the result to `AgentRuntime`, and return it

#### Scenario: Invoke an AgentRuntime without framework knowledge
- **WHEN** a caller provides an ordered platform message sequence to the returned runtime
- **THEN** the runtime SHALL support asynchronous complete invocation without requiring the caller to inspect the underlying framework object

#### Scenario: Stream normalized runtime events
- **WHEN** a caller streams an ordered platform message sequence through the returned runtime
- **THEN** the runtime SHALL yield normalized events capable of representing AI content, usage, tool calls, tool results, completion, failure, and cancellation

#### Scenario: Factory-specific creation option
- **WHEN** a caller supplies an additional option supported by the selected underlying factory
- **THEN** the Creator SHALL pass that option to the underlying factory without translating it into execution-time input or business state

#### Scenario: Factory initialization failure
- **WHEN** the underlying factory fails while constructing an AgentRuntime
- **THEN** AICore SHALL raise a stable Agent initialization error while preserving the original exception as its cause

### Requirement: Agent creation is independent of business and execution state

The AICore Agent module SHALL NOT query business modules, ORM, repositories, services, user permissions, or conversation state. Creator invocation and AgentRuntime construction SHALL NOT require an `ExecutionContext`, session, user identity, or conversation object. Runtime invocation SHALL receive already organized platform messages and optional opaque execution context from its caller.

#### Scenario: Import Agent creators without business modules
- **WHEN** the AICore Agent module is imported
- **THEN** it SHALL NOT require importing `boagent.modules.*` or accessing a business database

#### Scenario: Create an AgentRuntime from runtime dependencies only
- **WHEN** a caller invokes a Creator with runtime model and tool dependencies
- **THEN** the Creator SHALL NOT query or require business/session/user data

#### Scenario: Prompt is supplied at invocation time
- **WHEN** a caller invokes AgentRuntime with platform messages containing prompt and user context
- **THEN** AgentRuntime SHALL consume those messages without requiring prompt content during construction

#### Scenario: Approval lifecycle remains deferred
- **WHEN** an Agent Creator constructs the underlying AgentRuntime
- **THEN** it SHALL NOT require or emit an approval event or execution lifecycle event
