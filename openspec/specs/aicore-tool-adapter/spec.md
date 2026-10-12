# aicore-tool-adapter Specification

## Purpose
TBD

## Requirements

### Requirement: BaseAgentTool defines a complete platform tool contract

The system SHALL provide a `BaseAgentTool` template that contains a non-empty tool name, a non-empty tool description, a Pydantic input schema, and at least one concrete synchronous or asynchronous execution method. The template SHALL remain independent of LangChain's `BaseTool` type.

#### Scenario: Valid synchronous tool definition
- **WHEN** a tool provides a valid name, description, Pydantic schema, and concrete `run()` method
- **THEN** the tool definition SHALL be accepted for conversion

#### Scenario: Valid asynchronous tool definition
- **WHEN** a tool provides a valid name, description, Pydantic schema, and concrete `arun()` method
- **THEN** the tool definition SHALL be accepted for conversion

#### Scenario: Incomplete tool definition
- **WHEN** a tool is missing its name, description, schema, or both concrete execution methods
- **THEN** validation SHALL fail with a stable AICore tool definition error identifying the invalid field

### Requirement: Tool schemas are complete and model-readable

The system SHALL validate that a tool's Pydantic-generated input schema is an object schema and that every input field has an explicit type and non-empty description. Nested object fields and array item schemas SHALL also be validated, and undeclared additional properties SHALL be rejected by default.

#### Scenario: Complete input schema
- **WHEN** every input field has a type, description, required/default semantics, and valid nested schema
- **THEN** the schema SHALL be accepted for LangChain conversion

#### Scenario: Missing parameter description
- **WHEN** an input field has no non-empty description
- **THEN** validation SHALL fail before a LangChain tool object is created

#### Scenario: Extra input property
- **WHEN** a tool call contains a property not declared by the input schema
- **THEN** the schema configuration SHALL reject the extra property by default

### Requirement: BaseAgentTool converts to a LangChain tool

The system SHALL provide a conversion entry point that validates a `BaseAgentTool` and returns a LangChain `StructuredTool`. The conversion SHALL map name, description, input schema, synchronous execution, asynchronous execution, and supported LangChain behavior options to the resulting object.

#### Scenario: Convert synchronous tool
- **WHEN** a valid synchronous `BaseAgentTool` is converted
- **THEN** the result SHALL be a LangChain tool with matching name, description, input schema, and callable execution

#### Scenario: Convert asynchronous tool
- **WHEN** a valid asynchronous `BaseAgentTool` is converted and invoked asynchronously
- **THEN** the result SHALL call the tool's `arun()` method and return its result

#### Scenario: Preserve return_direct
- **WHEN** a `BaseAgentTool` sets `return_direct` to `true`
- **THEN** the resulting LangChain tool SHALL expose `return_direct` as `true`

### Requirement: Agent tool declaration can use a decorator

The system SHALL provide an optional `agent_tool` decorator that accepts the complete tool metadata and produces a platform tool definition that follows the same validation and LangChain conversion path as an explicitly instantiated `BaseAgentTool`.

#### Scenario: Decorate a valid function
- **WHEN** a function is decorated with a valid name, description, and input schema
- **THEN** the decorated result SHALL be usable to create a LangChain Agent tool

#### Scenario: Decorator metadata is incomplete
- **WHEN** the decorator is missing required metadata or the declared schema is incomplete
- **THEN** decoration or conversion SHALL fail with a stable tool definition error

### Requirement: AICore tool adapter remains independent of tool providers

The system SHALL accept already-created platform tool objects and SHALL NOT import concrete `builtin_tools`, business modules, database repositories, or HTTP/MCP implementations to create the LangChain tool.

#### Scenario: External tool provider supplies a tool
- **WHEN** an external provider constructs a valid `BaseAgentTool` and passes it to AICore
- **THEN** AICore SHALL convert it without knowing the provider's module or implementation source

#### Scenario: No business module dependency
- **WHEN** the AICore tool package is imported
- **THEN** it SHALL not require importing any `boagent.modules.*` package

### Requirement: Platform time tool provides UTC date and time

The system SHALL provide a platform-level time tool under `boagent/builtin_tools/time` that implements `BaseAgentTool`, accepts an empty object input, and returns the current UTC date and time using the existing common clock utilities.

#### Scenario: Invoke time tool synchronously
- **WHEN** the time tool is invoked synchronously with no arguments
- **THEN** it SHALL return a serializable UTC date/time result in the documented format

#### Scenario: Invoke time tool asynchronously
- **WHEN** the time tool is invoked asynchronously with no arguments
- **THEN** it SHALL return the same result shape and UTC convention as the synchronous method

#### Scenario: Convert time tool for an Agent
- **WHEN** the time tool is passed through the AICore conversion entry point
- **THEN** it SHALL produce a LangChain tool with complete name, description, and empty input schema
