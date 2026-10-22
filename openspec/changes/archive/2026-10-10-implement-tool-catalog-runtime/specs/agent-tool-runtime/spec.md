## ADDED Requirements

### Requirement: Agent tool bindings are validated before publication
The system SHALL resolve every Agent `tool_id` against the tool catalog during publication and SHALL verify that each tool is enabled, has a supported type, and has a valid type-specific implementation or configuration.

#### Scenario: Publish an Agent with a builtin tool
- **WHEN** an Agent references an enabled builtin `tool.time.get_current_time` that exists in the builtin registry
- **THEN** publication SHALL succeed and include the builtin tool identity and version in the immutable runtime snapshot

#### Scenario: Reject an unavailable binding
- **WHEN** an Agent references a missing, disabled, obsolete, or invalid tool
- **THEN** publication SHALL fail with a stable tool binding error and SHALL not create a runnable published snapshot

### Requirement: Published snapshots preserve tool execution configuration
A published Agent snapshot SHALL include each bound tool's immutable `tool_id`, `tool_type`, version, and all non-secret configuration required to recreate its runtime tool, rather than relying on the mutable draft catalog at execution time.

#### Scenario: Publish a custom HTTP tool
- **WHEN** an Agent is published with a valid HTTP tool
- **THEN** the snapshot SHALL contain its tool type, version, name, description, input schema, request configuration, and credential reference without plaintext secrets

#### Scenario: Keep old publication stable after catalog edits
- **WHEN** the current catalog metadata changes after an Agent version is published
- **THEN** the previously published snapshot SHALL retain its original tool metadata and version until explicitly republished

### Requirement: Runtime resolves builtin and HTTP tools through different factories
The system SHALL resolve builtin tools by looking up their `tool_id` in the in-memory builtin registry and SHALL resolve HTTP tools by constructing `HttpApiTool` from the validated snapshot configuration; both results SHALL pass through the common AICore conversion path.

#### Scenario: Instantiate a builtin runtime tool
- **WHEN** a runtime snapshot contains a `builtin` tool with a registered `tool_id`
- **THEN** the assembler SHALL instantiate the registered tool class and provide its converted LangChain tool to the Agent Creator

#### Scenario: Instantiate an HTTP runtime tool
- **WHEN** a runtime snapshot contains an enabled valid `http` tool
- **THEN** the assembler SHALL construct the generic HTTP tool from the snapshot and provide its converted LangChain tool to the Agent Creator

#### Scenario: Reject an unknown runtime type
- **WHEN** a runtime snapshot contains a tool type other than `builtin` or `http`
- **THEN** runtime assembly SHALL fail before creating the Agent

### Requirement: Runtime tool resources have request-scoped lifecycles
The system SHALL create runtime tool instances for an Agent assembly or execution lifecycle and SHALL NOT share mutable tool configuration, credentials, or HTTP client state across unrelated users or sessions.

#### Scenario: Assemble isolated tool instances
- **WHEN** two executions assemble the same published Agent
- **THEN** each execution SHALL receive tool instances whose mutable configuration and resolved credentials cannot affect the other execution
