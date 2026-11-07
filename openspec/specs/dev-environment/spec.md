# dev-environment Specification

## Purpose
TBD - created by archiving change frontend-foundation. Update Purpose after archive.
## Requirements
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

### Requirement: Vite development server
The system SHALL use Vite as the development server and build tool with configurable port from environment variables.

#### Scenario: Development server startup
- **WHEN** developer runs `pnpm dev` in the frontend workspace
- **THEN** Vite starts and serves the application on the configured port

#### Scenario: Hot module replacement
- **WHEN** developer modifies source files
- **THEN** Vite applies changes without full page reload where possible

#### Scenario: Fast refresh for React
- **WHEN** developer edits React components
- **THEN** component state is preserved and only the edited component updates

### Requirement: TypeScript compilation
The system SHALL compile TypeScript code with strict type checking enabled.

#### Scenario: Type checking during development
- **WHEN** developer writes code with type errors
- **THEN** TypeScript compiler reports errors in the terminal and IDE

#### Scenario: Type definitions availability
- **WHEN** developer imports third-party libraries
- **THEN** TypeScript finds type definitions from @types packages or built-in declarations

### Requirement: React Router configuration
The system SHALL use React Router for client-side routing with initial route structure.

#### Scenario: Root route navigation
- **WHEN** user navigates to the root path `/`
- **THEN** system displays the welcome page

#### Scenario: 404 handling
- **WHEN** user navigates to an undefined route
- **THEN** system displays a 404 not found page

#### Scenario: Route extensibility
- **WHEN** developers add new route definitions
- **THEN** router configuration accepts new routes without architectural changes

### Requirement: Tailwind CSS processing
The system SHALL process Tailwind CSS utility classes with the configured theme.

#### Scenario: Utility class application
- **WHEN** developer uses Tailwind classes in components
- **THEN** Vite processes and includes the necessary CSS in the bundle

#### Scenario: Custom theme values
- **WHEN** developer uses theme-specific values like primary color
- **THEN** Tailwind generates CSS with the configured purple color scheme

### Requirement: shadcn/ui component infrastructure
The system SHALL have shadcn/ui CLI configured to install and manage components.

#### Scenario: Component installation
- **WHEN** developer runs `pnpm dlx shadcn@latest add <component>`
- **THEN** component is installed to `src/components/ui/` with proper configuration

#### Scenario: Component imports
- **WHEN** developer imports shadcn components
- **THEN** components render with the configured theme variables

### Requirement: Path alias configuration
The system SHALL support `@/` path alias for cleaner imports from the src directory.

#### Scenario: Path alias usage
- **WHEN** developer imports using `@/components/Layout`
- **THEN** TypeScript and Vite resolve the path to `src/components/Layout`

#### Scenario: Path alias consistency
- **WHEN** imports use `@/` alias
- **THEN** both development and production builds resolve paths correctly

### Requirement: Development build performance
The development environment SHALL start and rebuild quickly to maintain developer productivity.

#### Scenario: Initial startup time
- **WHEN** developer starts the dev server
- **THEN** application is ready in under 5 seconds on typical hardware

#### Scenario: Rebuild time
- **WHEN** developer saves a file change
- **THEN** hot module replacement applies changes in under 1 second

