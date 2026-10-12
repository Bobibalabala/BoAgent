# module-middleware-base Specification

## Purpose
TBD

## Requirements

### Requirement: ModuleMiddlewareBase provides lifecycle hooks
The system SHALL provide a `ModuleMiddlewareBase` class that defines standard lifecycle hooks for module middleware: `before_request`, `after_response`, `on_error`, and `cleanup`.

#### Scenario: Subclass overrides before_request
- **WHEN** a subclass overrides `before_request` and a request arrives
- **THEN** the subclass's `before_request` method executes before `call_next`

#### Scenario: Subclass overrides after_response
- **WHEN** a subclass overrides `after_response` and a response is generated
- **THEN** the subclass's `after_response` method executes after `call_next` returns

#### Scenario: Subclass overrides cleanup
- **WHEN** a subclass overrides `cleanup` and request processing completes or fails
- **THEN** the subclass's `cleanup` method executes in the finally block

#### Scenario: Subclass overrides on_error
- **WHEN** a subclass overrides `on_error` and an exception occurs during request processing
- **THEN** the subclass's `on_error` method receives the exception and can return a custom response

### Requirement: AuditMiddlewareBase captures timing and audit data
The system SHALL provide an `AuditMiddlewareBase` class that automatically tracks request start time and calls `collect_audit_data` after response generation.

#### Scenario: Audit captures request duration
- **WHEN** a request is processed through audit middleware
- **THEN** `request.state.audit_start` is set before processing and duration is calculated after

#### Scenario: Subclass defines audit data
- **WHEN** a subclass implements `collect_audit_data` returning audit fields
- **THEN** those fields are passed to `save_audit_log` for persistence

### Requirement: PermissionMiddlewareBase enforces module permissions
The system SHALL provide a `PermissionMiddlewareBase` class that checks user permissions before allowing request processing.

#### Scenario: Unauthorized request without user
- **WHEN** a request arrives without `request.state.user`
- **THEN** the middleware raises HTTPException 401 Unauthorized

#### Scenario: Forbidden request with insufficient permissions
- **WHEN** a request arrives with a user but `check_permission` returns False
- **THEN** the middleware raises HTTPException 403 Forbidden

#### Scenario: Allowed request with valid permissions
- **WHEN** a request arrives with a user and `check_permission` returns True
- **THEN** the middleware allows the request to proceed to `call_next`

### Requirement: RateLimitMiddlewareBase enforces rate limits
The system SHALL provide a `RateLimitMiddlewareBase` class that checks rate limits before allowing request processing.

#### Scenario: Rate limit exceeded
- **WHEN** a request arrives and `check_rate_limit` returns False
- **THEN** the middleware raises HTTPException 429 Too Many Requests

#### Scenario: Within rate limit
- **WHEN** a request arrives and `check_rate_limit` returns True
- **THEN** the middleware allows the request to proceed to `call_next`

#### Scenario: Subclass defines rate limit key
- **WHEN** a subclass implements `get_rate_limit_key`
- **THEN** the returned key is used as the dimension for rate limiting (e.g., user_id:model)

#### Scenario: Subclass defines rate limit threshold
- **WHEN** a subclass implements `get_rate_limit`
- **THEN** the returned tuple (count, window_seconds) defines the rate limit threshold

### Requirement: MetricsMiddlewareBase records performance metrics
The system SHALL provide a `MetricsMiddlewareBase` class that tracks request duration and calls `get_metric_tags` after response generation.

#### Scenario: Metrics captures request duration
- **WHEN** a request is processed through metrics middleware
- **THEN** `request.state.metrics_start` is set before processing and duration is calculated after

#### Scenario: Subclass defines metric tags
- **WHEN** a subclass implements `get_metric_tags` returning tags
- **THEN** those tags are passed to `record_metrics` with duration and status code

### Requirement: Module middleware can be registered on module routers
The system SHALL allow module developers to register middleware instances on their module's APIRouter using `router.add_middleware`.

#### Scenario: Module registers audit middleware
- **WHEN** a module calls `router.add_middleware(AgentsAuditMiddleware)`
- **THEN** all routes in that router are wrapped by the audit middleware

#### Scenario: Multiple middleware registration
- **WHEN** a module registers multiple middleware in sequence
- **THEN** they execute in reverse order (last registered executes first, Starlette convention)

### Requirement: Base classes are exported from core.middleware
The system SHALL export all middleware base classes from `boagent.core.middleware` for module developers to import.

#### Scenario: Module imports AuditMiddlewareBase
- **WHEN** module code imports `from boagent.core.middleware import AuditMiddlewareBase`
- **THEN** the import succeeds and the class is available

#### Scenario: Module imports all base classes
- **WHEN** module code imports all base classes from `boagent.core.middleware`
- **THEN** all five base classes (ModuleMiddlewareBase, AuditMiddlewareBase, PermissionMiddlewareBase, RateLimitMiddlewareBase, MetricsMiddlewareBase) are available
