# infra-graph Specification

## Purpose
TBD

## Requirements

### Requirement: Graph store abstraction
The system SHALL provide an abstract base class `BaseGraphStore` that defines the interface for all graph database implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new graph store implementation is created
- **THEN** it MUST implement all abstract methods from `BaseGraphStore`

### Requirement: Connection management
The graph store SHALL support connection and disconnection operations.

#### Scenario: Connect to graph database
- **WHEN** client calls `connect()`
- **THEN** system establishes connection to the graph database

#### Scenario: Disconnect from graph database
- **WHEN** client calls `disconnect()`
- **THEN** system closes the connection and releases resources

### Requirement: Raw query execution
The graph store SHALL support executing raw query language statements.

#### Scenario: Execute query
- **WHEN** client calls `execute_query(query: str, params: dict)`
- **THEN** system executes the query and returns results

#### Scenario: Query with parameters
- **WHEN** client calls `execute_query` with parameterized query
- **THEN** system safely binds parameters and executes

#### Scenario: Query error handling
- **WHEN** query execution fails (syntax error, constraint violation)
- **THEN** system raises an appropriate exception with error details

### Requirement: Batch query execution
The graph store SHALL support executing multiple queries in a transaction.

#### Scenario: Execute batch queries
- **WHEN** client calls `execute_batch(queries: List[str])`
- **THEN** system executes all queries in a single transaction

#### Scenario: Batch rollback on error
- **WHEN** one query in a batch fails
- **THEN** system rolls back all changes in the batch

### Requirement: Graph schema operations
The graph store SHALL support creating and managing graph schemas.

#### Scenario: Create vertex type
- **WHEN** client calls `create_vertex_type(name, properties)`
- **THEN** system creates a vertex type with specified properties

#### Scenario: Create edge type
- **WHEN** client calls `create_edge_type(name, from_type, to_type, properties)`
- **THEN** system creates an edge type with specified constraints

### Requirement: Basic CRUD operations
The graph store SHALL provide convenience methods for common graph operations.

#### Scenario: Insert vertex
- **WHEN** client calls `insert_vertex(type, properties)`
- **THEN** system inserts a vertex and returns its ID

#### Scenario: Insert edge
- **WHEN** client calls `insert_edge(type, from_id, to_id, properties)`
- **THEN** system inserts an edge between two vertices

#### Scenario: Query neighbors
- **WHEN** client calls `get_neighbors(vertex_id, edge_type, direction)`
- **THEN** system returns all neighboring vertices through specified edge type

### Requirement: NebulaGraph production implementation
The system SHALL provide a `NebulaClient` implementation of `BaseGraphStore`.

#### Scenario: Nebula connection from settings
- **WHEN** system initializes `NebulaClient`
- **THEN** it SHALL read configuration from `settings.nebula_host`, `settings.nebula_port`, `settings.nebula_user`, `settings.nebula_password`

#### Scenario: Nebula query language support
- **WHEN** client executes queries using `NebulaClient`
- **THEN** system accepts nGQL (Nebula Graph Query Language) syntax

### Requirement: Factory function for dependency injection
The system SHALL provide a `get_graph_store()` factory function that returns the appropriate implementation.

#### Scenario: Production mode returns Nebula
- **WHEN** `settings.graph_store_type` is "nebula"
- **THEN** `get_graph_store()` returns a `NebulaClient` instance

#### Scenario: Disabled mode returns None
- **WHEN** `settings.graph_store_type` is "none" or not configured
- **THEN** `get_graph_store()` returns `None` or a no-op implementation

#### Scenario: Singleton behavior
- **WHEN** `get_graph_store()` is called multiple times
- **THEN** it returns the same instance (process-level singleton)

### Requirement: Query language abstraction
The graph store abstraction SHALL expose raw query execution, allowing different implementations to use their native query languages.

#### Scenario: Implementation-specific syntax
- **WHEN** business module uses `NebulaClient`
- **THEN** queries can use nGQL-specific syntax

#### Scenario: Portable operations
- **WHEN** business module uses convenience methods (insert_vertex, get_neighbors)
- **THEN** code works across different graph database implementations
