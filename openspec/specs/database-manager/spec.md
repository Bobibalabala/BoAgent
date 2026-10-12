# database-manager Specification

## Purpose
TBD

## Requirements

### Requirement: DatabaseManager must be a singleton
The DatabaseManager class SHALL implement the singleton pattern to ensure only one instance exists per process.

#### Scenario: Multiple get_instance calls return same instance
- **WHEN** `DatabaseManager.get_instance()` is called multiple times
- **THEN** all calls return the same instance object

### Requirement: DatabaseManager must support lazy initialization
The DatabaseManager SHALL create the engine and connection pool only when explicitly started via `startup()`.

#### Scenario: Instance created but not started
- **WHEN** `DatabaseManager.get_instance()` is called without calling `startup()`
- **THEN** engine and session factory are not yet created

#### Scenario: Started engine is available
- **WHEN** `startup()` is called
- **THEN** `get_engine()` returns a valid SQLAlchemy Engine

### Requirement: DatabaseManager must auto-detect database type
The DatabaseManager SHALL automatically detect database type (SQLite/MySQL/PostgreSQL) from the database_url and apply appropriate configuration.

#### Scenario: SQLite URL is provided
- **WHEN** database_url starts with "sqlite"
- **THEN** connection pool is disabled and check_same_thread=False is set

#### Scenario: MySQL URL is provided
- **WHEN** database_url starts with "mysql"
- **THEN** QueuePool is enabled with pool_size=5, max_overflow=10, pool_recycle=3600, pool_pre_ping=True

### Requirement: DatabaseManager must create Session instances
The DatabaseManager SHALL provide a `create_session()` method that creates new Session instances from the session factory.

#### Scenario: Create session after startup
- **WHEN** `create_session()` is called after `startup()`
- **THEN** a new SQLAlchemy Session instance is returned

#### Scenario: Create session before startup
- **WHEN** `create_session()` is called before `startup()`
- **THEN** RuntimeError is raised

### Requirement: DatabaseManager must support graceful shutdown
The DatabaseManager SHALL provide a `shutdown()` method that disposes the engine and releases all connections.

#### Scenario: Shutdown after startup
- **WHEN** `shutdown()` is called after `startup()`
- **THEN** all database connections are closed and engine is disposed

### Requirement: DatabaseManager must read database URL from settings
The DatabaseManager SHALL read the database connection URL from `settings.database_url` by default.

#### Scenario: No URL provided to constructor
- **WHEN** DatabaseManager is initialized without database_url parameter
- **THEN** it uses `settings.database_url`

### Requirement: DatabaseManager must support optional URL override
The DatabaseManager SHALL allow database_url to be provided in the constructor for testing scenarios.

#### Scenario: Custom URL provided
- **WHEN** DatabaseManager is initialized with a custom database_url
- **THEN** the custom URL is used instead of settings
