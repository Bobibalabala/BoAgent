## MODIFIED Requirements

### Requirement: Environment variable configuration
The system SHALL use .env files to manage environment-specific configuration including ports and API endpoints.

#### Scenario: Environment file loading
- **WHEN** application starts in development mode
- **THEN** system loads variables from .env.local or .env file

#### Scenario: Port configuration
- **WHEN** VITE_PORT environment variable is set
- **THEN** development server uses the configured port value

#### Scenario: Default port fallback
- **WHEN** VITE_PORT is not set
- **THEN** development server uses default port 7777

#### Scenario: Environment variables in code
- **WHEN** code accesses environment variables via import.meta.env
- **THEN** system provides type-safe access to VITE_ prefixed variables

#### Scenario: Production container configuration
- **WHEN** the production web and API containers are started with the deployment environment file
- **THEN** frontend routing and API service configuration use the injected production values without requiring development-only `.env` files inside the images
