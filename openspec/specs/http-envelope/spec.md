# http-envelope Specification

## Purpose
TBD - created by archiving change core-http-envelope. Update Purpose after archive.
## Requirements
### Requirement: Uniform JSON envelope

All HTTP JSON responses SHALL use the object `{ code, message, request_id, data, timestamp }`. Success SHALL set `code` to `0`. `timestamp` SHALL be an ISO-8601 datetime string. Domain timestamps in `data` remain millisecond integers when present.

#### Scenario: Health check success

- **WHEN** a client `GET /health`
- **THEN** the response body includes `code` `0`, a `message`, `request_id`, `data`, and ISO `timestamp`

#### Scenario: Pagination wrapper

- **WHEN** an endpoint returns a list via `page()`
- **THEN** `data` is `{ "items": <list>, "total": <int> }` and `code` is `0`

### Requirement: AppError base class

The system SHALL provide `AppError` with `status` (HTTP status), `code` (envelope business code), and `message`. Module-defined HTTP errors SHALL subclass `AppError`. Handlers SHALL register `AppError` once and SHALL NOT require a new handler per subclass.

#### Scenario: Module subclass is handled

- **WHEN** a route raises a subclass of `AppError`
- **THEN** the client receives that exception's `status`, `code`, and `message` in the envelope with `data` null

### Requirement: Core generic error codes

Core generic failures SHALL use `{HTTP status}00`. Modules SHALL NOT use codes ending in `00`. This change SHALL ship `NotFoundError` (`status` 404, `code` 40400) and `ConflictError` (`status` 409, `code` 40900). Validation failure SHALL use `42200`. Uncaught errors SHALL use `50000`. Success SHALL keep `code` `0`.

#### Scenario: Not found

- **WHEN** a route raises `NotFoundError`
- **THEN** HTTP status is 404, envelope `code` is `40400`, and `data` is null

#### Scenario: Conflict

- **WHEN** a route raises `ConflictError`
- **THEN** HTTP status is 409 and envelope `code` is `40900`

#### Scenario: Validation failure

- **WHEN** a request body fails Pydantic validation
- **THEN** HTTP status is 422, envelope `code` is `42200`, and the body is the uniform envelope not FastAPI `{ "detail": ... }`

#### Scenario: Uncaught exception

- **WHEN** a route raises an exception that is not `AppError` and not a validation error
- **THEN** HTTP status is 500, envelope `code` is `50000`, and the body does not include a stack trace

### Requirement: Missing request id fallback

If `request.state` has no `request_id`, the envelope `request_id` SHALL be `'-'`.

#### Scenario: Health without middleware

- **WHEN** `/health` is called before request-id middleware exists
- **THEN** the envelope still includes `request_id` equal to `'-'` or a generated id if state is later populated

