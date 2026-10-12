# service-management-script Specification

## Purpose
TBD

## Requirements

### Requirement: Script shall provide service lifecycle management
The script SHALL provide commands to start, stop, restart, and query status of frontend and backend services.

#### Scenario: Start both services with default ports
- **WHEN** user runs `./scripts/boagent.sh start`
- **THEN** backend starts on port 8888 and frontend starts on port 7777

#### Scenario: Start both services with custom ports
- **WHEN** user runs `./scripts/boagent.sh start --backend-port 8000 --frontend-port 3000`
- **THEN** backend starts on port 8000 and frontend starts on port 3000

#### Scenario: Stop all running services
- **WHEN** user runs `./scripts/boagent.sh stop`
- **THEN** both backend and frontend processes are terminated gracefully

#### Scenario: Restart services
- **WHEN** user runs `./scripts/boagent.sh restart`
- **THEN** script stops existing processes and starts new ones with the same port configuration

#### Scenario: Query service status
- **WHEN** user runs `./scripts/boagent.sh status`
- **THEN** script displays whether each service is running with PID and port information

### Requirement: Script shall support independent service control
The script SHALL allow users to start and stop frontend or backend services independently.

#### Scenario: Start backend only
- **WHEN** user runs `./scripts/boagent.sh start-backend --port 8000`
- **THEN** only backend service starts on port 8000

#### Scenario: Start frontend only
- **WHEN** user runs `./scripts/boagent.sh start-frontend --port 3000`
- **THEN** only frontend service starts on port 3000

#### Scenario: Stop backend only
- **WHEN** user runs `./scripts/boagent.sh stop-backend`
- **THEN** only backend process is terminated, frontend continues running

#### Scenario: Stop frontend only
- **WHEN** user runs `./scripts/boagent.sh stop-frontend`
- **THEN** only frontend process is terminated, backend continues running

### Requirement: Script shall manage process state through PID files
The script SHALL store process IDs in `.run/backend.pid` and `.run/frontend.pid` for process tracking and management.

#### Scenario: PID file creation on start
- **WHEN** a service starts successfully
- **THEN** its PID is written to the corresponding `.run/*.pid` file

#### Scenario: PID file removal on stop
- **WHEN** a service is stopped
- **THEN** its PID file is removed from `.run/` directory

#### Scenario: Stale PID detection
- **WHEN** script reads a PID file but the process is not running
- **THEN** script removes the stale PID file and reports the service as stopped

### Requirement: Script shall capture service logs
The script SHALL redirect service output to log files in `.run/logs/` directory for debugging and monitoring.

#### Scenario: Log file creation
- **WHEN** a service starts
- **THEN** stdout and stderr are redirected to `.run/logs/<service>.log`

#### Scenario: View logs for specific service
- **WHEN** user runs `./scripts/boagent.sh logs backend`
- **THEN** script displays the last 50 lines of backend log file

#### Scenario: View logs for all services
- **WHEN** user runs `./scripts/boagent.sh logs all`
- **THEN** script displays logs from both services with service name prefixes

### Requirement: Script shall perform graceful shutdown
The script SHALL attempt graceful termination with SIGTERM before forcing with SIGKILL.

#### Scenario: Graceful shutdown succeeds
- **WHEN** script sends SIGTERM to a service
- **THEN** script waits 5 seconds for process to exit before considering it stopped

#### Scenario: Force kill after timeout
- **WHEN** a service does not exit within 5 seconds after SIGTERM
- **THEN** script sends SIGKILL to force termination

### Requirement: Script shall validate environment dependencies
The script SHALL check for required commands (uvicorn, pnpm) before attempting to start services.

#### Scenario: Missing backend dependency
- **WHEN** uvicorn command is not available
- **THEN** script exits with error message indicating uvicorn is required

#### Scenario: Missing frontend dependency
- **WHEN** pnpm command is not available
- **THEN** script exits with error message indicating pnpm is required

### Requirement: Script shall prevent duplicate service instances
The script SHALL detect if a service is already running before starting a new instance.

#### Scenario: Attempt to start already running service
- **WHEN** user tries to start a service that is already running
- **THEN** script displays a warning and exits without starting duplicate process
