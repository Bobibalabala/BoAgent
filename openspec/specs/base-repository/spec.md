# base-repository Specification

## Purpose
TBD

## Requirements

### Requirement: BaseRepository must be generic over entity type
The BaseRepository class SHALL be generic (Generic[T]) to support type-safe operations with any ORM model.

#### Scenario: Repository instantiated with specific model
- **WHEN** UserRepository inherits from `BaseRepository[UserORM]`
- **THEN** all methods return UserORM type

#### Scenario: Type checking works correctly
- **WHEN** IDE or type checker analyzes repository code
- **THEN** method return types match the generic parameter

### Requirement: BaseRepository must accept Session in constructor
The BaseRepository SHALL accept a Session instance and model class in its constructor.

#### Scenario: Repository created with UoW session
- **WHEN** repository is instantiated with `session` from UnitOfWork
- **THEN** repository uses that session for all operations

### Requirement: BaseRepository must provide get_by_id operation
The BaseRepository SHALL provide a `get_by_id(id)` method that retrieves an entity by its primary key.

#### Scenario: Entity exists
- **WHEN** `get_by_id()` is called with an existing ID
- **THEN** the entity object is returned

#### Scenario: Entity does not exist
- **WHEN** `get_by_id()` is called with a non-existent ID
- **THEN** None is returned

### Requirement: BaseRepository must provide save operation
The BaseRepository SHALL provide a `save(entity)` method that persists an entity (insert or update).

#### Scenario: New entity is saved
- **WHEN** `save()` is called with a new entity
- **THEN** entity is added to session and flushed

#### Scenario: Entity ID is available after save
- **WHEN** entity with auto-generated ID is saved
- **THEN** entity.id contains the generated value after flush

### Requirement: BaseRepository must provide delete operation
The BaseRepository SHALL provide a `delete(entity)` method that marks an entity for deletion.

#### Scenario: Entity is deleted
- **WHEN** `delete()` is called with an entity
- **THEN** entity is marked for deletion in session

### Requirement: BaseRepository must provide delete_by_id operation
The BaseRepository SHALL provide a `delete_by_id(id)` method that deletes an entity by ID.

#### Scenario: Entity exists and is deleted
- **WHEN** `delete_by_id()` is called with existing ID
- **THEN** entity is deleted and True is returned

#### Scenario: Entity does not exist
- **WHEN** `delete_by_id()` is called with non-existent ID
- **THEN** no error occurs and False is returned

### Requirement: BaseRepository must provide exists operation
The BaseRepository SHALL provide an `exists(id)` method that checks if an entity exists.

#### Scenario: Entity exists
- **WHEN** `exists()` is called with existing ID
- **THEN** True is returned

#### Scenario: Entity does not exist
- **WHEN** `exists()` is called with non-existent ID
- **THEN** False is returned

### Requirement: BaseRepository must provide list_by_ids operation
The BaseRepository SHALL provide a `list_by_ids(ids)` method for batch retrieval.

#### Scenario: Multiple entities retrieved
- **WHEN** `list_by_ids()` is called with list of IDs
- **THEN** list of entities matching those IDs is returned

#### Scenario: Empty list provided
- **WHEN** `list_by_ids()` is called with empty list
- **THEN** empty list is returned

### Requirement: BaseRepository must provide list_all operation
The BaseRepository SHALL provide a `list_all(limit)` method to retrieve all entities.

#### Scenario: All entities retrieved
- **WHEN** `list_all()` is called without limit
- **THEN** all entities are returned

#### Scenario: Limited results
- **WHEN** `list_all(limit=10)` is called
- **THEN** at most 10 entities are returned

### Requirement: BaseRepository must provide count operation
The BaseRepository SHALL provide a `count()` method that returns the total number of entities.

#### Scenario: Count entities
- **WHEN** `count()` is called
- **THEN** total number of entities in table is returned

### Requirement: BaseRepository must not call commit
The BaseRepository SHALL NOT call `session.commit()` or `session.rollback()` in any method.

#### Scenario: Save does not commit
- **WHEN** `save()` is called
- **THEN** only `session.add()` and `session.flush()` are called, not commit

#### Scenario: Delete does not commit
- **WHEN** `delete()` is called
- **THEN** only `session.delete()` is called, not commit

### Requirement: BaseRepository must support subclass custom queries
The BaseRepository SHALL allow subclasses to add custom query methods using `select()`.

#### Scenario: Subclass adds get_by_email
- **WHEN** UserRepository defines `get_by_email(email)`
- **THEN** method uses `select(UserORM).where(...)` to query

#### Scenario: Custom query returns correct type
- **WHEN** custom query method is called
- **THEN** return type matches repository's generic parameter
