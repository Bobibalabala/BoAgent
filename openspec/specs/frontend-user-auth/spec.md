# Frontend User Authentication


# frontend-user-auth Specification

## Purpose
TBD
## Requirements

### Requirement: Provide accessible login and registration pages

The web application MUST provide separate public `/login` and `/register` routes using an authentication layout that does not render the authenticated workspace sidebar. The login form MUST accept username and password. The registration form MUST accept username and password and MAY accept email and nickname, matching the backend contract. Both forms MUST use labeled controls, keyboard-operable actions, visible focus indication, and responsive layouts. Password values MUST NOT be persisted or logged.

#### Scenario: Open login page while unauthenticated
- **WHEN** an unauthenticated visitor opens `/login`
- **THEN** the application renders the login form in the authentication layout without the workspace sidebar

#### Scenario: Open registration page
- **WHEN** a visitor opens `/register`
- **THEN** the application renders username and password fields and optional email and nickname fields

#### Scenario: Submit invalid form values
- **WHEN** a visitor submits a form with missing or invalid required values
- **THEN** the application prevents the request and presents an accessible validation message associated with the form or field

### Requirement: Authenticate against the existing users API

The frontend MUST call `POST /api/v1/users/login` with username and password and `POST /api/v1/users/register` with username, password, and optional email/nickname. The frontend MUST parse the standard response envelope and MUST treat a response as successful only when the HTTP request succeeds and envelope `code` is zero. API errors MUST be converted to stable user-facing messages without exposing stack traces, secrets, or internal implementation details.

#### Scenario: Log in with valid credentials
- **WHEN** the visitor submits valid credentials and the login API returns a successful envelope containing an access token and user
- **THEN** the frontend establishes the authenticated session and navigates to the intended internal destination or `/`

#### Scenario: Reject invalid login credentials
- **WHEN** the login API returns an authentication failure
- **THEN** the frontend displays a generic invalid-credentials message and does not establish a session

#### Scenario: Register a new account
- **WHEN** the visitor submits valid registration values and the registration API returns a successful envelope
- **THEN** the frontend displays a registration success confirmation and directs the visitor to login without treating the account as authenticated

#### Scenario: Handle API and network failures
- **WHEN** an API returns a validation, conflict, server error, unexpected envelope, or network failure
- **THEN** the frontend displays an actionable non-sensitive message and leaves the user able to correct input or retry

### Requirement: Persist and restore the authenticated session

The frontend MUST persist the login access token under one documented storage key and MUST NOT persist the user's password. On application initialization, when a token exists, the frontend MUST call `GET /api/v1/users/me` with a Bearer Authorization header before rendering protected content. Authenticated requests MUST attach the current access token. If session validation returns 401 or the token is malformed or absent, the frontend MUST clear the session. A 403 response MUST NOT be treated as an active authorized session.

#### Scenario: Restore a valid session after reload
- **WHEN** the application starts with a stored token and `/users/me` returns the current user successfully
- **THEN** the frontend restores the authenticated user and renders the requested protected route

#### Scenario: Clear an invalid session
- **WHEN** the stored token is rejected by `/users/me` with 401
- **THEN** the frontend removes the token and user state and requires login before rendering protected content

#### Scenario: Keep password out of persistent storage
- **WHEN** a user logs in or registers
- **THEN** the frontend stores no password in local or session storage

### Requirement: Protect workspace routes and preserve internal return destinations

Routes designated as protected MUST require a validated authenticated session. When an unauthenticated visitor requests a protected route, the application MUST redirect to `/login` while preserving the internal pathname and query for post-login navigation. After successful login, the application MUST return to that internal destination when valid; otherwise it MUST navigate to `/`. External redirect destinations MUST NOT be accepted. Public authentication pages MUST remain reachable without a token. Registration success MUST provide a clear path to login and MUST NOT automatically create a frontend session.

#### Scenario: Redirect an unauthenticated visitor from a protected route
- **WHEN** an unauthenticated visitor opens a protected workspace route
- **THEN** the application redirects to `/login` and preserves the requested internal destination

#### Scenario: Return to the requested page after login
- **WHEN** the visitor logs in successfully after being redirected from a protected route
- **THEN** the application navigates to that preserved internal route

#### Scenario: Reject an external redirect destination
- **WHEN** login state contains a destination outside the application origin or route space
- **THEN** the application ignores it and navigates to `/`

#### Scenario: Keep registration separate from login
- **WHEN** registration succeeds
- **THEN** the application navigates to or offers `/login` and does not store an access token

### Requirement: Test frontend authentication behavior

The frontend MUST include automated tests for auth API request construction and envelope/error parsing, login and registration form outcomes, session persistence and restoration, protected-route redirects, post-login navigation, and invalid-session cleanup. Tests MUST assert observable results and MUST NOT require a live backend for unit-level cases.

#### Scenario: Verify successful authentication flow
- **WHEN** frontend authentication tests run with a successful mocked login response
- **THEN** assertions verify the Bearer session state and expected internal navigation

#### Scenario: Verify failed authentication and registration flow
- **WHEN** frontend tests run with mocked invalid credentials, duplicate registration, validation, or network errors
- **THEN** assertions verify visible user feedback and that no invalid session is established

#### Scenario: Verify protected-route session behavior
- **WHEN** frontend tests exercise missing, valid, and rejected stored tokens
- **THEN** assertions verify redirect, restoration, and cleanup behavior respectively
