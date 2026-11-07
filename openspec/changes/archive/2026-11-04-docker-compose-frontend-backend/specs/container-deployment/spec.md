## ADDED Requirements

### Requirement: Production application images
The repository SHALL provide reproducible production images for the backend API and frontend web application using the project's pinned runtime and dependency requirements.

#### Scenario: Backend image starts the API
- **WHEN** the backend image is started with valid external-service environment variables
- **THEN** it runs the FastAPI application on `0.0.0.0:7778` without requiring a host-installed Python environment

#### Scenario: Frontend image serves the built application
- **WHEN** the frontend image is built from the repository
- **THEN** it serves the generated React/Vite static assets from an Nginx runtime image without running the Vite development server

### Requirement: External infrastructure configuration
The deployment SHALL accept MySQL, Redis, S3-compatible storage, and Milvus connection settings from environment variables and SHALL use external Milvus for production vector storage.

#### Scenario: Production vector backend selection
- **WHEN** the API container starts with `VECTOR_STORE_TYPE=milvus` and valid Milvus settings
- **THEN** the application initializes the external Milvus client and does not use a local Chroma store

#### Scenario: External service endpoints
- **WHEN** deployment variables reference external service hostnames
- **THEN** the API uses those hostnames for database, Redis, object storage, and Milvus connections instead of assuming `localhost`

#### Scenario: Missing required credentials
- **WHEN** a required database, cache, security, or external vector configuration value is absent or invalid
- **THEN** the API fails clearly during configuration or startup rather than silently falling back to a local infrastructure service

### Requirement: Two-service Compose deployment
The repository SHALL provide a Docker Compose configuration whose long-running services are limited to `api` and `web`.

#### Scenario: Compose service scope
- **WHEN** an operator inspects the default Compose configuration
- **THEN** it defines only the backend API and frontend web application services and does not define MySQL, Redis, MinIO/S3, Milvus, Elasticsearch, Celery, or Flower containers

#### Scenario: Internal API routing
- **WHEN** the Compose stack is running
- **THEN** the web container can reach the API at the Compose service name and API port without requiring the API port to be published to the host

#### Scenario: Web host exposure
- **WHEN** an operator starts the default Compose stack
- **THEN** the web service publishes the configured host-facing HTTP port and is the default browser entrypoint

### Requirement: SPA and API reverse proxy
The web runtime SHALL serve SPA routes and proxy API requests to the API service.

#### Scenario: API request proxying
- **WHEN** a browser requests a path under `/api/`
- **THEN** Nginx forwards the request to the `api` Compose service while preserving the request path and relevant headers

#### Scenario: Client-side route fallback
- **WHEN** a browser requests a valid frontend client-side route directly
- **THEN** Nginx returns the SPA entry document instead of a static-file 404

### Requirement: Explicit database migration
The deployment SHALL document and support running Alembic migrations with the backend image as an explicit release step, without automatically migrating on every API container startup.

#### Scenario: Migration execution
- **WHEN** an operator runs the documented migration command against the external database
- **THEN** Alembic executes using the same backend image and environment configuration that will run the API

#### Scenario: API startup after migration
- **WHEN** the migration step succeeds and the Compose stack is started
- **THEN** the API starts without attempting a second implicit migration

### Requirement: Runtime data persistence
The deployment SHALL document persistence options for backend-local runtime directories while treating external infrastructure as the source of truth for business, object, and vector data.

#### Scenario: Runtime volume mounting
- **WHEN** an operator enables the documented runtime volumes
- **THEN** `.data`, workspace, and debug workspace files remain available after API container recreation

#### Scenario: External vector persistence
- **WHEN** production uses external Milvus
- **THEN** no local Chroma volume is required for vector data persistence

### Requirement: Deployment lifecycle script
The repository SHALL provide an executable deployment script under `deploy/` that manages only the frontend and backend application containers and preserves named runtime volumes during normal recreation operations.

#### Scenario: Help output
- **WHEN** an operator runs `./deploy/deploy.sh -h` or `./deploy/deploy.sh --help`
- **THEN** the script exits successfully and prints a detailed command-line description including usage, available commands, options, environment-file behavior, volume preservation rules, and destructive cleanup warnings

- **WHEN** an operator runs the documented deploy command with a valid environment file
- **THEN** the script builds the application images and starts or updates the `api` and `web` services

#### Scenario: Container recreation preserves volumes
- **WHEN** an operator runs the documented recreate operation
- **THEN** the script removes and recreates application containers without deleting named runtime volumes

#### Scenario: Stop without data deletion
- **WHEN** an operator runs the documented stop operation
- **THEN** the script stops and removes application containers while retaining named runtime volumes

#### Scenario: Explicit destructive cleanup
- **WHEN** an operator requests volume deletion
- **THEN** the script requires an explicit destructive command or confirmation and clearly warns that local runtime data will be deleted

#### Scenario: External services remain unmanaged
- **WHEN** any deployment script operation runs
- **THEN** it does not create, remove, restart, or initialize external MySQL, Redis, S3/MinIO, or Milvus services

The repository SHALL provide verification steps for image build, Nginx configuration, API health, frontend loading, and external-service configuration.

#### Scenario: Build verification
- **WHEN** an operator runs the documented image build command
- **THEN** both application images build successfully from a clean checkout using the tracked lockfiles and dependency manifests

#### Scenario: Health verification
- **WHEN** the running web container and API dependencies are healthy
- **THEN** the documented health request returns the application's successful health response through the deployment entrypoint
