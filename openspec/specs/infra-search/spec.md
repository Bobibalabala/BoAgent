# infra-search Specification

## Purpose
TBD

## Requirements

### Requirement: Search client abstraction
The system SHALL provide an abstract base class `BaseSearchClient` that defines the interface for all full-text search implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new search client implementation is created
- **THEN** it MUST implement all abstract methods from `BaseSearchClient`

### Requirement: Connection management
The search client SHALL support connection and disconnection operations.

#### Scenario: Connect to search engine
- **WHEN** client calls `connect()`
- **THEN** system establishes connection to the search engine

#### Scenario: Disconnect from search engine
- **WHEN** client calls `disconnect()`
- **THEN** system closes the connection and releases resources

### Requirement: Index management
The search client SHALL support creating and managing search indexes.

#### Scenario: Create index with mappings
- **WHEN** client calls `create_index(name, mappings)`
- **THEN** system creates an index with specified field mappings

#### Scenario: Delete index
- **WHEN** client calls `delete_index(name)`
- **THEN** system removes the index and all its documents

#### Scenario: Index exists check
- **WHEN** client calls `exists_index(name)`
- **THEN** system returns whether the index exists

### Requirement: Document indexing
The search client SHALL support indexing documents for search.

#### Scenario: Index single document
- **WHEN** client calls `index_document(index, doc_id, document)`
- **THEN** system indexes the document with the specified ID

#### Scenario: Bulk index documents
- **WHEN** client calls `bulk_index(index, documents)`
- **THEN** system indexes all documents in a batch

#### Scenario: Update existing document
- **WHEN** client calls `index_document` with an existing doc_id
- **THEN** system updates the document (upsert behavior)

### Requirement: Full-text search
The search client SHALL support searching documents by text query.

#### Scenario: Simple text search
- **WHEN** client calls `search(index, query="user query")`
- **THEN** system returns matching documents ranked by relevance

#### Scenario: Search with filters
- **WHEN** client calls `search` with filters (e.g., `{"type": "skill"}`)
- **THEN** system returns only documents matching both query and filters

#### Scenario: Paginated search
- **WHEN** client calls `search` with `offset=10, limit=20`
- **THEN** system returns results from offset 10 to 30

#### Scenario: Search with highlighting
- **WHEN** client calls `search` with `highlight=True`
- **THEN** system returns matching documents with highlighted query terms

### Requirement: Document deletion
The search client SHALL support deleting documents from index.

#### Scenario: Delete by ID
- **WHEN** client calls `delete_document(index, doc_id)`
- **THEN** system removes the document from the index

#### Scenario: Delete by query
- **WHEN** client calls `delete_by_query(index, query)`
- **THEN** system removes all documents matching the query

### Requirement: Aggregation support
The search client SHALL support aggregations for analytics.

#### Scenario: Count by field
- **WHEN** client calls `aggregate(index, agg_type="terms", field="category")`
- **THEN** system returns document counts grouped by category

#### Scenario: Multiple aggregations
- **WHEN** client calls `aggregate` with multiple aggregation definitions
- **THEN** system returns all aggregation results

### Requirement: Elasticsearch production implementation
The system SHALL provide an `ElasticsearchClient` implementation of `BaseSearchClient`.

#### Scenario: Elasticsearch connection from settings
- **WHEN** system initializes `ElasticsearchClient`
- **THEN** it SHALL read configuration from `settings.elasticsearch_url`

#### Scenario: Connection pooling
- **WHEN** multiple operations use the Elasticsearch client
- **THEN** system SHALL reuse connections from a connection pool

### Requirement: Factory function for dependency injection
The system SHALL provide a `get_search_client()` factory function that returns the appropriate implementation.

#### Scenario: Production mode returns Elasticsearch
- **WHEN** `settings.search_client_type` is "elasticsearch"
- **THEN** `get_search_client()` returns an `ElasticsearchClient` instance

#### Scenario: Disabled mode returns None
- **WHEN** `settings.search_client_type` is "none" or not configured
- **THEN** `get_search_client()` returns `None` or a no-op implementation

#### Scenario: Singleton behavior
- **WHEN** `get_search_client()` is called multiple times
- **THEN** it returns the same instance (process-level singleton)

### Requirement: Business layer index management
The search client SHALL accept arbitrary index names, and business modules are responsible for index naming conventions.

#### Scenario: No index prefix enforcement
- **WHEN** client calls `create_index(name="any-index-name")`
- **THEN** system creates the index with the exact name without modification

#### Scenario: Business module controls structure
- **WHEN** a business module needs structured indexes (e.g., `skills-v1`, `tools-v2`)
- **THEN** the module constructs the index name before calling search client
