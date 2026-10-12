# database-operation-rules Specification

## Purpose
TBD

## Requirements

### Requirement: Backend rules must document BaseRepository usage
The `.cursor/rules/backend.mdc` file SHALL include a section documenting how to use `BaseRepository` for implementing module repositories.

#### Scenario: Developer reads backend rules
- **WHEN** developer opens `.cursor/rules/backend.mdc`
- **THEN** they find clear documentation on inheriting `BaseRepository` and implementing custom queries

#### Scenario: Example code is provided
- **WHEN** developer reads BaseRepository documentation
- **THEN** concrete example shows inheriting BaseRepository and adding custom methods

### Requirement: Backend rules must list allowed database operations
The `.cursor/rules/backend.mdc` file SHALL provide a clear list of allowed database operations for repository implementations.

#### Scenario: Developer implements a repository
- **WHEN** developer writes a repository method
- **THEN** they can verify the operation is in the allowed list (get_by_id, save, delete, list_by_ids, select queries)

### Requirement: Backend rules must list prohibited database operations
The `.cursor/rules/backend.mdc` file SHALL provide a clear list of prohibited database operations with explanations.

#### Scenario: Code review finds raw SQL
- **WHEN** reviewer sees `session.execute(text("SELECT..."))`
- **THEN** they can reference the prohibition in backend rules

#### Scenario: Repository attempts cross-table join
- **WHEN** repository code includes JOIN operations in write methods
- **THEN** rules clearly state this is prohibited

#### Scenario: Repository calls commit
- **WHEN** repository code calls `session.commit()`
- **THEN** rules state this violates UnitOfWork pattern

### Requirement: Backend rules must document multi-table operation strategies
The `.cursor/rules/backend.mdc` file SHALL document the recommended strategy for handling multi-table operations (Service composing multiple Repositories).

#### Scenario: Developer needs to create related entities
- **WHEN** developer needs to create Agent and AgentConfig together
- **THEN** rules guide them to use Service layer to compose two repositories

#### Scenario: Developer needs to query across tables
- **WHEN** developer needs to display Agent list with Config info
- **THEN** rules explain CQRS separation: write through repos, read can JOIN directly

### Requirement: Backend rules must define repository responsibility boundaries
The `.cursor/rules/backend.mdc` file SHALL clearly define what repositories are responsible for and what they must NOT do.

#### Scenario: Repository includes business logic
- **WHEN** code review finds business rules in repository
- **THEN** rules clarify repositories only handle data access, not business logic

#### Scenario: Repository calls another repository
- **WHEN** repository code calls another repository
- **THEN** rules state this violates single responsibility and should be in Service

### Requirement: CLAUDE.md must prompt for database operation rules
The `CLAUDE.md` file SHALL include a prompt that database operations must follow documented rules.

#### Scenario: AI assistant modifies repository code
- **WHEN** AI assistant is asked to implement database operations
- **THEN** CLAUDE.md prompts them to check and follow database operation rules

#### Scenario: AI assistant creates new repository
- **WHEN** AI assistant creates a new repository file
- **THEN** CLAUDE.md directs them to backend.mdc for implementation guidelines

### Requirement: CLAUDE.md must reference rule locations
The `CLAUDE.md` file SHALL clearly indicate where detailed database operation rules are documented.

#### Scenario: Developer asks AI about database patterns
- **WHEN** developer asks how to implement a repository
- **THEN** AI references `.cursor/rules/backend.mdc` and `backend/boagent/core/db/db.md`

### Requirement: Rules must remain synchronized across documents
The `db.md`, `backend.mdc`, and `CLAUDE.md` files SHALL maintain consistent information about database operation rules.

#### Scenario: Rules are updated
- **WHEN** database operation rules change in `db.md`
- **THEN** corresponding sections in `backend.mdc` and `CLAUDE.md` are updated in the same commit

#### Scenario: Developer finds conflicting guidance
- **WHEN** developer compares rules across documents
- **THEN** they find consistent guidance (same operations allowed/prohibited)

### Requirement: Backend rules must document CQRS pattern for queries
The `.cursor/rules/backend.mdc` file SHALL document that read-only queries can bypass repository pattern for optimization.

#### Scenario: Developer needs complex query for list page
- **WHEN** developer needs to query multiple tables for display
- **THEN** rules allow creating QueryService with direct JOIN queries

#### Scenario: Write operation needs multiple tables
- **WHEN** developer needs to save to multiple tables
- **THEN** rules require using Service to compose repositories, not direct JOIN
