## ADDED Requirements

### Requirement: Tool catalog reads expose only usable tools to regular users
The system SHALL expose authenticated tool catalog read operations under `/api/v1/tools/` and `/api/v1/tools/{tool_id}`. For a non-admin caller, the response SHALL include only non-deleted tools whose `enabled` and `implementation_available` values are true. A non-admin request for a disabled, unavailable, or deleted tool SHALL not reveal its configuration and SHALL use the platform's not-found behavior.

#### Scenario: Regular user lists usable tools
- **WHEN** an authenticated non-admin user requests `GET /api/v1/tools/`
- **THEN** the response contains only enabled, implementation-available, non-deleted builtin and HTTP tools

#### Scenario: Regular user cannot inspect disabled tool details
- **WHEN** an authenticated non-admin user requests `GET /api/v1/tools/{tool_id}` for a disabled or unavailable tool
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
The frontend SHALL load tool options for Agent editing from the authenticated tool catalog rather than a placeholder empty resource service. New selections SHALL be limited to enabled and implementation-available tools. Existing selected tools that become unavailable SHALL remain visible with an explicit warning and SHALL not be silently removed.

#### Scenario: Agent editor loads available tools
- **WHEN** a user opens the tools section of an Agent editor
- **THEN** the editor requests the real tool catalog and displays selectable usable tools with type and description

#### Scenario: Existing unavailable binding is visible
- **WHEN** an Agent draft contains a tool ID that is no longer enabled or implementation-available
- **THEN** the editor preserves that selected ID in the form and displays that the tool is unavailable

#### Scenario: Agent cannot publish unavailable binding
- **WHEN** a user attempts to publish an Agent whose selected tool is disabled, unavailable, or missing
- **THEN** the backend rejects publication without changing the current published version or published snapshot
