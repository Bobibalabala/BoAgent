## ADDED Requirements

### Requirement: HTTP tools are instantiated from a fixed runtime template
The system SHALL provide a generic `HttpApiTool` implementation that receives validated database configuration, uses the catalog name, description, and dynamically built input model, and exposes the result as a valid `BaseAgentTool`.

#### Scenario: Build an HTTP tool with a dynamic input model
- **WHEN** a valid HTTP tool configuration contains parameter definitions for `city` and `limit`
- **THEN** the system SHALL build a restricted Pydantic model, expose its generated schema as `args_schema`, and preserve the configured tool name and description

#### Scenario: Reject an invalid persisted schema
- **WHEN** an HTTP tool's parameter definitions cannot reproduce its persisted input schema
- **THEN** runtime construction SHALL fail before the tool is bound to an Agent

### Requirement: HTTP tool execution maps validated arguments to an outbound request
The system SHALL map validated tool arguments only to configured query, path, header, form, or JSON request locations and SHALL call the shared asynchronous HTTP client with configured limits.

#### Scenario: Execute a JSON request
- **WHEN** the Agent invokes a configured POST HTTP tool with valid arguments
- **THEN** the tool SHALL send only the configured mapped arguments in the JSON body and return a string or JSON-serializable result according to the response policy

#### Scenario: Execute a query request
- **WHEN** the Agent invokes a configured GET HTTP tool with valid arguments
- **THEN** the tool SHALL send only the configured query parameters and SHALL not silently include undeclared arguments

#### Scenario: Handle an HTTP failure
- **WHEN** the remote endpoint times out, exceeds the response limit, or returns a configured failure status
- **THEN** the tool SHALL raise or translate the error into a stable tool execution failure without exposing credentials

### Requirement: HTTP tool requests enforce outbound security policies
HTTP tool construction and execution SHALL allow only HTTP(S) URLs and SHALL enforce configured timeout, redirect, request-size, response-size, and private-address/SSRF restrictions.

#### Scenario: Reject a private or metadata address
- **WHEN** a custom HTTP tool URL resolves to a loopback, link-local, private, or cloud metadata address disallowed by policy
- **THEN** the system SHALL reject construction or execution before sending the request

#### Scenario: Keep credentials out of snapshots and logs
- **WHEN** an HTTP tool with authentication is published or executed
- **THEN** the system SHALL retain only a credential reference in snapshots and redact secrets from logs and error messages
