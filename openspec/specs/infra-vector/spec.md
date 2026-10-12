# infra-vector Specification

## Purpose
TBD

## Requirements

### Requirement: Vector store abstraction
The system SHALL provide an abstract base class `BaseVectorStore` that defines the interface for all vector database implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new vector store implementation is created
- **THEN** it MUST implement all abstract methods from `BaseVectorStore`

### Requirement: Connection management
The vector store SHALL support connection and disconnection operations.

#### Scenario: Connect to vector database
- **WHEN** client calls `connect()`
- **THEN** system establishes connection to the vector database

#### Scenario: Disconnect from vector database
- **WHEN** client calls `disconnect()`
- **THEN** system closes the connection and releases resources

#### Scenario: Lazy connection
- **WHEN** client calls an operation without explicitly calling `connect()`
- **THEN** system automatically establishes connection on first use

### Requirement: Collection management
The vector store SHALL support creating and managing collections (or indexes).

#### Scenario: Create collection with dimension
- **WHEN** client calls `create_collection(name, dimension=768)`
- **THEN** system creates a collection that accepts 768-dimensional vectors

#### Scenario: Create collection with metadata schema
- **WHEN** client calls `create_collection` with metadata field definitions
- **THEN** system creates a collection with typed metadata support

### Requirement: Vector insertion
The vector store SHALL support inserting documents with their embeddings and metadata.

#### Scenario: Insert single document
- **WHEN** client calls `insert(collection, documents=["text"], embeddings=[[0.1, ...]], metadata=[{"key": "value"}])`
- **THEN** system stores the document and returns its ID

#### Scenario: Batch insert documents
- **WHEN** client calls `insert` with multiple documents
- **THEN** system stores all documents and returns their IDs

#### Scenario: Insert without metadata
- **WHEN** client calls `insert` without metadata parameter
- **THEN** system stores documents with embeddings only

### Requirement: Similarity search
The vector store SHALL support similarity search by query embedding.

#### Scenario: Search with top-k
- **WHEN** client calls `similarity_search(collection, query_embedding, k=10)`
- **THEN** system returns the 10 most similar documents with scores

#### Scenario: Search with metadata filter
- **WHEN** client calls `similarity_search` with `filter={"type": "conversation"}`
- **THEN** system returns only documents matching the filter

#### Scenario: Empty search results
- **WHEN** no documents match the query or filter
- **THEN** system returns an empty list

### Requirement: Vector deletion
The vector store SHALL support deleting vectors by ID.

#### Scenario: Delete by IDs
- **WHEN** client calls `delete(collection, ids=["id1", "id2"])`
- **THEN** system removes the specified vectors

#### Scenario: Delete non-existent IDs
- **WHEN** client calls `delete` with non-existent IDs
- **THEN** system completes without error (idempotent)

### Requirement: Milvus production implementation
The system SHALL provide a `MilvusClient` implementation of `BaseVectorStore`.

#### Scenario: Milvus connection from settings
- **WHEN** system initializes `MilvusClient`
- **THEN** it SHALL read configuration from `settings.milvus_host` and `settings.milvus_port`

### Requirement: Memory implementation for testing
The system SHALL provide an `InMemoryVectorStore` implementation for testing without external dependencies.

#### Scenario: In-memory vector operations
- **WHEN** test code uses `InMemoryVectorStore`
- **THEN** all operations work in-memory using naive similarity computation

### Requirement: Factory function for dependency injection
The system SHALL provide a `get_vector_store()` factory function that returns the appropriate implementation.

#### Scenario: Production mode returns Milvus
- **WHEN** `settings.vector_store_type` is "milvus"
- **THEN** `get_vector_store()` returns a `MilvusClient` instance

#### Scenario: Test mode returns memory
- **WHEN** `settings.vector_store_type` is "memory"
- **THEN** `get_vector_store()` returns an `InMemoryVectorStore` instance

#### Scenario: Singleton behavior
- **WHEN** `get_vector_store()` is called multiple times
- **THEN** it returns the same instance (process-level singleton)

### Requirement: Embedding generation is caller responsibility
The vector store SHALL accept pre-computed embeddings and NOT handle embedding generation internally.

#### Scenario: Caller provides embeddings
- **WHEN** business module calls `insert` with documents and embeddings
- **THEN** vector store stores the provided embeddings without modification

#### Scenario: Embedding model selection
- **WHEN** business module needs to use a specific embedding model
- **THEN** business module generates embeddings before calling vector store
