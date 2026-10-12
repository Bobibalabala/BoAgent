# infra-http-client Specification

## Purpose
TBD

## Requirements

### Requirement: HTTP client supports synchronous and asynchronous requests
The infrastructure layer SHALL provide separate synchronous and asynchronous clients for outbound HTTP requests, and both clients SHALL support the same common HTTP method semantics.

#### Scenario: Synchronous GET request
- **WHEN** a caller invokes the synchronous client with method `GET` and a valid URL
- **THEN** the client sends the request and returns the platform response model without exposing the underlying HTTP library response object

#### Scenario: Asynchronous POST request
- **WHEN** a caller awaits the asynchronous client with method `POST` and a valid URL
- **THEN** the client sends the request without blocking the event loop and returns the same response model shape as the synchronous client

#### Scenario: Supported HTTP methods
- **WHEN** a caller uses `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD`, or `OPTIONS`
- **THEN** the selected client sends that method through the common request API or its corresponding convenience method

### Requirement: HTTP requests accept common request options
The clients SHALL support URL, query parameters, request headers, JSON data, form data, text content, raw bytes, and generic authentication options, with request-level values taking precedence over defaults where applicable.

#### Scenario: Query parameters and headers
- **WHEN** a caller supplies query parameters and custom headers
- **THEN** the outgoing request contains the encoded query parameters and headers

#### Scenario: JSON request body
- **WHEN** a caller supplies a JSON request body
- **THEN** the client serializes it as JSON and sends the corresponding content type unless the caller explicitly overrides it

#### Scenario: Authentication options
- **WHEN** a caller supplies Basic, Bearer, or API Key authentication configuration
- **THEN** the client applies the corresponding authentication information to the outgoing request

### Requirement: HTTP responses use a platform response model
The clients SHALL return a serializable response model containing at least the final URL, status code, response headers, and a parsed or raw response body, and SHALL NOT require callers to depend on `aiohttp` or `httpx` response classes.

#### Scenario: JSON response
- **WHEN** an HTTP response declares or contains a JSON body that can be parsed
- **THEN** the response model exposes the parsed JSON value as the body

#### Scenario: Text response
- **WHEN** an HTTP response is not parsed as JSON
- **THEN** the response model exposes its decoded text or bytes according to the requested response mode

#### Scenario: Non-success status without automatic raising
- **WHEN** the server returns a non-2xx status and status raising is not requested
- **THEN** the client returns the response model with the original status code rather than hiding it

#### Scenario: Explicit status raising
- **WHEN** the server returns a non-2xx status and the caller requests status raising
- **THEN** the client raises the defined HTTP status exception containing the status and request URL

### Requirement: Client lifecycle is explicit and reusable
The clients SHALL reuse their underlying sessions for multiple requests and SHALL provide startup/shutdown or context-manager operations that close the underlying resources.

#### Scenario: Reuse connection session
- **WHEN** a caller sends multiple requests through one initialized client
- **THEN** the client reuses its managed underlying session or connection pool

#### Scenario: Close client resources
- **WHEN** a caller exits the client context or invokes its shutdown operation
- **THEN** the underlying synchronous or asynchronous session is closed and subsequent use fails with a defined lifecycle error or requires reinitialization

### Requirement: HTTP defaults load from environment configuration
The HTTP client SHALL load default timeout, proxy, TLS/certificate, connection-pool, retry, and response-size settings from the application Settings, which SHALL support values supplied through `.env` and process environment variables.

#### Scenario: Environment overrides default timeout
- **WHEN** an HTTP timeout variable is present in `.env` or the process environment
- **THEN** newly configured clients use that value as the default timeout

#### Scenario: Proxy configuration
- **WHEN** a proxy URL is configured through Settings
- **THEN** outgoing requests use the configured proxy unless a request-level override is provided

#### Scenario: TLS and certificate configuration
- **WHEN** TLS verification, CA certificate, or client certificate settings are configured
- **THEN** the underlying client applies those settings to new sessions

### Requirement: Timeout and network failures use stable exceptions
The clients SHALL expose configured connection, read, and total timeout behavior and SHALL translate transport, DNS, TLS, and timeout failures into stable client exception types.

#### Scenario: Request timeout
- **WHEN** an operation exceeds its configured timeout
- **THEN** the client raises the defined timeout exception and includes the target URL without exposing credentials

#### Scenario: Connection failure
- **WHEN** the target cannot be resolved or a connection cannot be established
- **THEN** the client raises the defined network exception with the original cause available for debugging

### Requirement: Retry behavior is explicit and method-aware
The clients SHALL default to no automatic retries and SHALL only retry configured transient failures; non-idempotent methods SHALL NOT be retried unless the caller explicitly opts in.

#### Scenario: Retries disabled by default
- **WHEN** a transient network failure occurs with the default configuration
- **THEN** the client fails once without issuing an automatic second request

#### Scenario: Idempotent retry
- **WHEN** retries are enabled for an idempotent method and a configured transient status or transport failure occurs
- **THEN** the client retries according to the configured maximum attempts and backoff

#### Scenario: Non-idempotent request retry blocked
- **WHEN** retries are enabled globally but a `POST` request fails transiently and explicit non-idempotent retry permission is absent
- **THEN** the client does not repeat the `POST` request

### Requirement: Client permits caller-provided addresses
The clients SHALL not apply URL, hostname, IP range, or protocol allowlist restrictions beyond the capabilities and validation of the underlying HTTP libraries.

#### Scenario: Request arbitrary HTTP or HTTPS address
- **WHEN** a caller supplies a syntactically supported HTTP or HTTPS address, including a private or local address
- **THEN** the client attempts the request subject to ordinary connection, TLS, and timeout configuration
