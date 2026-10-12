# unit-of-work Specification

## Purpose
TBD

## Requirements

### Requirement: UnitOfWork must manage Session lifecycle
The UnitOfWork class SHALL create a Session on enter and close it on exit.

#### Scenario: Enter context creates Session
- **WHEN** entering a `with UnitOfWork()` block
- **THEN** a new Session is created and assigned to `uow.session`

#### Scenario: Exit context closes Session
- **WHEN** exiting a `with UnitOfWork()` block
- **THEN** the Session is closed and connection is returned to pool

### Requirement: UnitOfWork must commit on successful completion
The UnitOfWork SHALL commit the transaction when exiting the context without exceptions.

#### Scenario: No exception during execution
- **WHEN** code within the UnitOfWork context completes without raising exceptions
- **THEN** `session.commit()` is called before closing

#### Scenario: Changes are persisted
- **WHEN** entity is saved within UnitOfWork and no exception occurs
- **THEN** changes are committed to database

### Requirement: UnitOfWork must rollback on exception
The UnitOfWork SHALL rollback the transaction when an exception is raised within the context.

#### Scenario: Exception raised during execution
- **WHEN** code within the UnitOfWork context raises an exception
- **THEN** `session.rollback()` is called before closing

#### Scenario: Changes are not persisted
- **WHEN** entity is saved within UnitOfWork but exception is raised
- **THEN** changes are rolled back and not persisted to database

### Requirement: UnitOfWork must always close Session
The UnitOfWork SHALL ensure Session is closed regardless of success or failure.

#### Scenario: Session closed after commit
- **WHEN** UnitOfWork exits successfully
- **THEN** Session is closed after commit

#### Scenario: Session closed after rollback
- **WHEN** UnitOfWork exits with exception
- **THEN** Session is closed after rollback

### Requirement: UnitOfWork must provide manual commit method
The UnitOfWork SHALL provide a `commit()` method for explicit transaction commits within the context.

#### Scenario: Manual commit within context
- **WHEN** `uow.commit()` is called within the context
- **THEN** transaction is committed immediately

### Requirement: UnitOfWork must provide manual rollback method
The UnitOfWork SHALL provide a `rollback()` method for explicit transaction rollbacks within the context.

#### Scenario: Manual rollback within context
- **WHEN** `uow.rollback()` is called within the context
- **THEN** transaction is rolled back immediately

### Requirement: UnitOfWork must support nested usage in same request
The UnitOfWork SHALL work correctly when multiple repositories use the same UnitOfWork instance.

#### Scenario: Multiple repositories share UnitOfWork
- **WHEN** two repositories are instantiated with the same `uow.session`
- **THEN** both repositories operate within the same transaction

#### Scenario: Atomic multi-repository operations
- **WHEN** repo A and repo B both save entities within one UnitOfWork
- **THEN** either both commits succeed or both rollback together
