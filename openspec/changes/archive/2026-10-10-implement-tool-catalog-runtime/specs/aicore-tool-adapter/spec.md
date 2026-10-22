## MODIFIED Requirements

### Requirement: AICore tool adapter remains independent of tool providers
The system SHALL accept already-created platform tool objects or explicitly supplied type-specific construction inputs and SHALL NOT import concrete `builtin_tools`, business modules, database repositories, or HTTP/MCP implementations to discover or persist tool definitions. AICore MAY expose separate factories that receive a registered builtin class or a validated HTTP tool configuration from the caller.

#### Scenario: External builtin provider supplies a registered class
- **WHEN** an external assembly layer supplies a validated builtin `BaseAgentTool` class from its registry
- **THEN** AICore SHALL instantiate or adapt it without scanning modules or querying the tool database

#### Scenario: External HTTP provider supplies validated configuration
- **WHEN** an external assembly layer supplies a validated HTTP tool configuration
- **THEN** AICore SHALL construct or adapt the generic HTTP tool without querying business modules or persisting the configuration

#### Scenario: No business module dependency
- **WHEN** the AICore tool package is imported
- **THEN** it SHALL not require importing any `boagent.modules.*` package or concrete tool catalog implementation

### Requirement: BaseAgentTool defines a complete platform tool contract
The system SHALL provide a `BaseAgentTool` template that contains a non-empty immutable-by-convention `tool_id` for builtin implementations, a non-empty tool name, a non-empty tool description, a Pydantic input schema, and at least one concrete synchronous or asynchronous execution method. The template SHALL remain independent of LangChain's `BaseTool` type.

#### Scenario: Valid builtin tool definition
- **WHEN** a builtin tool class provides a fixed `tool_id`, valid name, description, Pydantic schema, and concrete execution method
- **THEN** the tool definition SHALL be accepted for registry validation and LangChain conversion

#### Scenario: Valid HTTP-created tool definition
- **WHEN** the HTTP tool factory supplies a validated name, description, dynamic Pydantic schema, and concrete execution method
- **THEN** the resulting `BaseAgentTool` SHALL be accepted for LangChain conversion

### Requirement: AICore exposes distinct type-specific construction paths
The system SHALL provide separate construction paths for a registered builtin tool class and a validated HTTP tool configuration, and SHALL route both resulting `BaseAgentTool` objects through the same validation and LangChain conversion behavior.

#### Scenario: Create a builtin tool instance
- **WHEN** a caller supplies a valid registered builtin tool class
- **THEN** the builtin construction path SHALL create an instance whose `tool_id` and metadata match the class definition

#### Scenario: Create an HTTP tool instance
- **WHEN** a caller supplies a validated HTTP configuration
- **THEN** the HTTP construction path SHALL create a generic configured HTTP tool with a dynamically generated input schema

#### Scenario: Reject invalid type-specific input
- **WHEN** either construction path receives an invalid class, missing required metadata, or invalid schema
- **THEN** it SHALL fail with a stable AICore tool definition or conversion error before returning a LangChain tool
