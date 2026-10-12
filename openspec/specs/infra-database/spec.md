# infra-database Specification

## Purpose
TBD

## Requirements

### Requirement: Database connection management
The system SHALL provide `DatabaseManager` to manage database connections and lifecycle.

#### Scenario: Startup creates engine
- **WHEN** application calls `DatabaseManager.startup()`
- **THEN** system creates SQLAlchemy engine from `settings.database_url`

#### Scenario: Shutdown closes connections
- **WHEN** application calls `DatabaseManager.shutdown()`
- **THEN** system disposes the engine and closes all connections

#### Scenario: Async startup
- **WHEN** application calls `DatabaseManager.astartup()`
- **THEN** system creates async engine for async operations

### Requirement: Session factory
The system SHALL provide session factory functions for database access.

#### Scenario: Get sync session
- **WHEN** code calls `get_db_session()`
- **THEN** system returns a new SQLAlchemy Session

#### Scenario: Get async session
- **WHEN** code calls `get_async_db_session()`
- **THEN** system returns a new async SQLAlchemy Session

#### Scenario: Session context manager
- **WHEN** code uses session in a context manager
- **THEN** system automatically closes the session on exit

### Requirement: Unit of work pattern
The system SHALL provide `UnitOfWork` for transaction management.

#### Scenario: Commit on success
- **WHEN** code uses `with UnitOfWork()` and exits normally
- **THEN** system commits the transaction

#### Scenario: Rollback on exception
- **WHEN** code uses `with UnitOfWork()` and raises an exception
- **THEN** system rolls back the transaction

#### Scenario: Async unit of work
- **WHEN** code uses `async with UnitOfWork()` 
- **THEN** system manages async transaction boundaries

### Requirement: Repository base class
The system SHALL provide `BaseRepository` for database operations.

#### Scenario: Type-safe repository
- **WHEN** a module creates a repository inheriting `BaseRepository[Model]`
- **THEN** all methods are type-checked for that model

#### Scenario: Basic CRUD operations
- **WHEN** repository calls `get_by_id`, `save`, `delete`
- **THEN** system performs the corresponding database operation

#### Scenario: Repository does not commit
- **WHEN** repository modifies data
- **THEN** it SHALL NOT call commit (transaction managed by UnitOfWork)

## Requirements

### Requirement: Module location change
The database module SHALL be located at `core/infra/database/` instead of `core/db/`.

#### Scenario: Import from new location
- **WHEN** code imports database utilities
- **THEN** it SHALL use `from core.infra.database import ...`

#### Scenario: Old location removed
- **WHEN** migration is complete
- **THEN** `core/db/` directory SHALL NOT exist

### Requirement: API backward compatibility
The database module SHALL maintain all existing class names and method signatures.

#### Scenario: DatabaseManager API unchanged
- **WHEN** code uses `DatabaseManager.startup()`, `DatabaseManager.get_engine()`
- **THEN** methods work exactly as before the migration

#### Scenario: UnitOfWork API unchanged
- **WHEN** code uses `with UnitOfWork()` or `async with UnitOfWork()`
- **THEN** behavior is identical to pre-migration

#### Scenario: BaseRepository API unchanged
- **WHEN** repositories inherit from `BaseRepository`
- **THEN** all methods and signatures remain the same
