# tool-management Specification

## Purpose
TBD

## Requirements

### Requirement: Tool catalog reads expose only usable tools to regular users
The system SHALL expose authenticated tool catalog read operations under `/api/v1/tools/` and `/api/v1/tools/{tool_id}`. For the Agent-binding catalog list, the response SHALL include all non-deleted tools whose `enabled` value is true, including tools whose `implementation_available` value is false, and SHALL provide `implementation_available` so clients can distinguish display from bindability. The list SHALL support optional case-insensitive partial matching over tool name and description and page-based pagination with a total count. A non-admin request for a disabled, unavailable, or deleted individual tool SHALL not reveal its configuration and SHALL use the platform's not-found behavior. Administrator catalog reads SHALL continue to include all non-deleted tools with enabled and implementation-availability state.

#### Scenario: Regular user lists enabled tools including unavailable implementations
- **WHEN** an authenticated non-admin user requests `GET /api/v1/tools/`
- **THEN** the response contains enabled, non-deleted builtin and HTTP tools, including those with `implementation_available=0`, and exposes their implementation-availability state without exposing secrets

#### Scenario: Search enabled tools by partial keyword
- **WHEN** an authenticated non-admin user requests `GET /api/v1/tools/?keyword=<keyword>`
- **THEN** the response contains enabled, non-deleted tools whose name or description contains the keyword using case-insensitive partial matching, with pagination metadata

#### Scenario: Disabled tools are excluded from binding catalog
- **WHEN** an authenticated non-admin user requests the tool catalog and a tool is disabled or deleted
- **THEN** that tool is not included in the catalog response

#### Scenario: Regular user cannot inspect unavailable tool details
- **WHEN** a non-admin user requests an individual tool that is disabled, implementation-unavailable, or deleted
- **THEN** the API returns a not-found response without exposing its configuration

#### Scenario: Administrator lists all active catalog records
- **WHEN** an authenticated administrator requests `GET /api/v1/tools/admin`
- **THEN** the response contains all non-deleted tools and includes enabled and implementation-availability state

### Requirement: Tool catalog mutations require administrator authorization
The system SHALL require the administrator role for creating HTTP tools, updating HTTP tools, enabling tools, disabling tools, and invoking tool tests. Regular users SHALL receive a forbidden response and SHALL NOT mutate tool state through any route.

#### Scenario: Regular user cannot create a tool
- **WHEN** a non-admin user submits a valid HTTP tool creation request
- **THEN** the API returns forbidden and no catalog record is created

#### Scenario: Regular user cannot change tool state
- **WHEN** a non-admin user requests an enable or disable operation
- **THEN** the API returns forbidden and the tool's enabled state is unchanged

#### Scenario: Administrator can update an HTTP tool
- **WHEN** an administrator submits a valid update for an HTTP tool
- **THEN** the API persists the changed metadata or configuration and advances the tool version

#### Scenario: Builtin identity remains immutable
- **WHEN** an administrator attempts to edit a builtin tool or change its type or fixed identifier
- **THEN** the API rejects the operation and preserves the builtin record

### Requirement: Administrators can test a saved tool with runtime-equivalent execution
The system SHALL expose an authenticated administrator-only test operation for a saved tool. The request SHALL contain only validated invocation arguments and SHALL NOT allow callers to override URL, method, headers, authentication, timeout, or response policy. Builtin tests SHALL instantiate the registered builtin implementation; HTTP tests SHALL instantiate the saved HTTP configuration through the same runtime validation and mapping path used by Agent execution.

#### Scenario: Test builtin tool successfully
- **WHEN** an administrator tests an available builtin tool with valid arguments
- **THEN** the service executes the registered builtin implementation and returns a successful structured result

#### Scenario: Test HTTP tool successfully
- **WHEN** an administrator tests an available HTTP tool with valid arguments
- **THEN** the service sends one request using the saved URL, method, mappings, headers, response mode, and timeout, and returns success, status code when available, duration, response body, and truncation state

#### Scenario: Test request cannot override saved configuration
- **WHEN** a test request includes URL, method, headers, authentication, or timeout fields in addition to arguments
- **THEN** the API rejects the request or ignores those fields according to strict request validation and uses only the saved configuration

#### Scenario: Test disabled tool is rejected
- **WHEN** an administrator tests a disabled, unavailable, or deleted tool
- **THEN** the API returns a stable conflict or not-found error and does not issue an outbound request

#### Scenario: HTTP failure returns safe diagnostic result
- **WHEN** the tested HTTP service times out, cannot be reached, returns a non-success status, or returns an unparsable response
- **THEN** the test result identifies failure without exposing stack traces, credentials, or request secrets

### Requirement: Tool testing enforces outbound request safety
The system SHALL apply the same public HTTP URL validation, timeout bounds, response-size limit, and input-schema validation used by runtime HTTP tools when executing an administrator test. The test endpoint SHALL not become a general-purpose SSRF proxy.

#### Scenario: Reject private or loopback target
- **WHEN** a saved HTTP tool points to localhost, a loopback address, a private address, or a metadata endpoint
- **THEN** the test is rejected before any outbound request is made

#### Scenario: Limit test duration and response size
- **WHEN** a tested HTTP endpoint exceeds the configured timeout or response-size limit
- **THEN** the test finishes with a bounded failure or truncated result and does not hold the request indefinitely

### Requirement: Tool management UI provides distinct catalog and administration surfaces
The frontend SHALL provide `/tools` for authenticated users to browse usable tools and `/admin/tools` for administrators to manage the full active catalog. The administrator surface SHALL support search/filter, details, HTTP tool create/edit, enable/disable, loading/error/empty states, and test actions. Regular users SHALL not be shown management controls.

#### Scenario: Regular user sees usable tool catalog
- **WHEN** a regular user opens `/tools`
- **THEN** the page loads usable tools and shows details without create, edit, enable, disable, or test controls

#### Scenario: Administrator manages tools
- **WHEN** an administrator opens `/admin/tools`
- **THEN** the page shows management controls appropriate to each tool type and reflects action loading and errors

#### Scenario: HTTP tool form validates parameters
- **WHEN** an administrator creates or edits an HTTP tool
- **THEN** the form supports URL, method, description, parameter definitions, parameter mappings, headers, response mode, and timeout, and reports invalid or duplicate parameter definitions before submission where possible

#### Scenario: Administrator views test result
- **WHEN** an administrator submits valid test arguments
- **THEN** the UI disables duplicate submission, shows progress, and renders success or failure with status, duration, truncation, and safe response content

### Requirement: Agent tool binding uses the real usable tool catalog
The frontend SHALL load Agent tool options from the authenticated tool catalog and SHALL display a searchable, scrollable list of enabled, non-deleted tools. Each item SHALL show whether it is bound based on the Agent's `tool_ids`. New selections SHALL be limited to implementation-available tools. Existing selected tools that become unavailable SHALL remain visible with an explicit warning and SHALL not be silently removed; users SHALL be able to remove such a binding. The Agent edit-state SHALL persist only tool IDs.

#### Scenario: Agent editor loads and searches enabled tools
- **WHEN** a user opens the tools section or enters a search keyword
- **THEN** the editor requests the default or matching enabled catalog page and displays each result's type, description, implementation state, and binding checkbox

#### Scenario: Existing unavailable binding is visible and removable
- **WHEN** an Agent draft contains a tool ID that is no longer implementation-available
- **THEN** the editor preserves that selected ID, displays an explicit warning, permits unbinding, and does not permit binding it again

#### Scenario: Agent cannot publish unavailable binding
- **WHEN** a user attempts to publish an Agent whose selected tool is disabled, unavailable, or missing
- **THEN** the backend rejects publication without changing the current published version or published snapshot

#### Scenario: Agent saves tool IDs without definitions
- **WHEN** a user saves an Agent with selected tools
- **THEN** the create or update request persists the selected IDs only and does not accept client-provided tool definitions as authoritative configuration
