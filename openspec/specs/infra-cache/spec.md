## ADDED Requirements

### Requirement: Cache store abstraction
The system SHALL provide an abstract base class `BaseCacheStore` that defines the interface for all cache implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new cache implementation is created
- **THEN** it MUST implement all abstract methods from `BaseCacheStore`

### Requirement: Key-value operations
The cache store SHALL support basic key-value operations: get, set, delete, exists.

#### Scenario: Get existing key
- **WHEN** client calls `get(key)` for an existing key
- **THEN** system returns the cached value

#### Scenario: Get non-existent key
- **WHEN** client calls `get(key)` for a non-existent key
- **THEN** system returns `None`

#### Scenario: Set with TTL
- **WHEN** client calls `set(key, value, ttl=60)`
- **THEN** system stores the value and expires it after 60 seconds

#### Scenario: Delete key
- **WHEN** client calls `delete(key)`
- **THEN** system removes the key from cache

### Requirement: Atomic counter operations
The cache store SHALL support atomic increment operations for rate limiting and counting.

#### Scenario: Increment counter
- **WHEN** client calls `incr(key, delta=1)`
- **THEN** system atomically increments the counter and returns the new value

#### Scenario: Increment non-existent key
- **WHEN** client calls `incr(key)` for a non-existent key
- **THEN** system initializes the key to 0, increments to 1, and returns 1

### Requirement: Distributed lock support
The cache store SHALL support distributed locking for coordination across processes.

#### Scenario: Acquire available lock
- **WHEN** client calls `acquire_lock(lock_key, timeout=10)`
- **THEN** system acquires the lock and returns `True`

#### Scenario: Acquire held lock
- **WHEN** client calls `acquire_lock(lock_key)` for an already-held lock
- **THEN** system returns `False` without blocking

#### Scenario: Release lock
- **WHEN** client calls `release_lock(lock_key)` for a held lock
- **THEN** system releases the lock

### Requirement: Redis production implementation
The system SHALL provide a `RedisClient` implementation of `BaseCacheStore` using Redis.

#### Scenario: Redis connection from settings
- **WHEN** system initializes `RedisClient`
- **THEN** it SHALL read connection URL from `settings.redis_url`

#### Scenario: Connection pooling
- **WHEN** multiple operations use the Redis client
- **THEN** system SHALL reuse connections from a connection pool

### Requirement: Memory implementation for testing
The system SHALL provide an `MemoryCacheClient` implementation for testing without external dependencies.

#### Scenario: In-memory storage
- **WHEN** test code uses `MemoryCacheClient`
- **THEN** all operations work in-memory without requiring Redis

### Requirement: Factory function for dependency injection
The system SHALL provide a `get_cache_store()` factory function that returns the appropriate implementation.

#### Scenario: Production mode returns Redis
- **WHEN** `settings.cache_type` is "redis"
- **THEN** `get_cache_store()` returns a `RedisClient` instance

#### Scenario: Test mode returns memory
- **WHEN** `settings.cache_type` is "memory"
- **THEN** `get_cache_store()` returns a `MemoryCacheClient` instance

#### Scenario: Singleton behavior
- **WHEN** `get_cache_store()` is called multiple times
- **THEN** it returns the same instance (process-level singleton)
