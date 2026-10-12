# dev-environment-stability Specification

## Purpose
TBD

## Requirements

### Requirement: Frontend dependencies SHALL be locked to exact versions
The project SHALL use exact version numbers (without ^ or ~) for all frontend core dependencies to prevent automatic upgrades that could introduce breaking changes.

#### Scenario: Package.json uses exact versions
- **WHEN** examining frontend/apps/web/package.json
- **THEN** all dependencies use exact version numbers without ^ or ~ prefix

#### Scenario: Lock file is committed
- **WHEN** checking version control
- **THEN** pnpm-lock.yaml is tracked and committed to ensure reproducible installs

### Requirement: Frontend configuration documentation SHALL be maintained and enforced
The project SHALL provide comprehensive frontend configuration documentation that is actively referenced in development workflows to prevent configuration errors.

#### Scenario: Tailwind v4 documentation exists
- **WHEN** developer encounters Tailwind CSS issues
- **THEN** docs/tailwind-v4.md provides troubleshooting guide for common v4-specific problems

#### Scenario: Frontend setup guide exists
- **WHEN** new developer joins the project
- **THEN** docs/frontend-setup.md provides step-by-step environment setup instructions

#### Scenario: CLAUDE.md enforces documentation checks
- **WHEN** AI assistant works on frontend code
- **THEN** CLAUDE.md contains explicit instructions to consult frontend configuration docs before making changes

### Requirement: Startup script SHALL validate port availability
The script SHALL check if required ports are available before attempting to start services and provide actionable error messages if ports are occupied.

#### Scenario: Backend port is available
- **WHEN** starting backend service on specified port
- **THEN** script checks port availability and proceeds if free

#### Scenario: Backend port is occupied
- **WHEN** starting backend service on occupied port
- **THEN** script displays error message with port number and command to kill occupying process

#### Scenario: Frontend port is available
- **WHEN** starting frontend service on specified port
- **THEN** script checks port availability and proceeds if free

#### Scenario: Frontend port is occupied
- **WHEN** starting frontend service on occupied port
- **THEN** script displays error message with port number and command to kill occupying process

### Requirement: Startup script SHALL use configurable ports with sensible defaults
The startup script SHALL use hardcoded default ports that can be overridden via command-line arguments.

#### Scenario: Default ports are used
- **WHEN** starting services without port arguments
- **THEN** startup script uses default ports (backend 8888, frontend 7777)

#### Scenario: Command-line arguments override defaults
- **WHEN** user provides --backend-port or --frontend-port flags
- **THEN** command-line values take precedence over default values
