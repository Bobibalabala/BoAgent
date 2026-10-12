# infra-cache Specification

## Purpose
TBD

## Requirements

### Requirement: Cache store abstraction
The system SHALL provide an abstract base class `BaseCacheStore` that defines the interface for all cache implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new cache implementation is created
- **THEN** it MUST implement all abstract methods from `BaseCacheStore`

### Requirement: Redis 客户端单例管理
系统 SHALL 通过类级单例模式提供全局唯一的 RedisClient 实例，确保整个应用共享同一个连接池。

#### Scenario: 多次实例化返回同一对象
- **WHEN** 代码中多次调用 `RedisClient()`
- **THEN** 所有调用返回同一个实例（`cache1 is cache2`）

#### Scenario: 连接池只创建一次
- **WHEN** 第一次访问 `client` 属性
- **THEN** 创建 Redis 连接池
- **WHEN** 后续访问 `client` 属性
- **THEN** 复用已创建的连接池，不重复创建

### Requirement: 同步和异步客户端支持
系统 SHALL 同时提供同步（`client`）和异步（`async_client`）Redis 客户端，支持不同的使用场景。

#### Scenario: 同步客户端懒加载
- **WHEN** 首次访问 `redis_client.client`
- **THEN** 创建同步 Redis 客户端并返回

#### Scenario: 异步客户端懒加载
- **WHEN** 首次访问 `redis_client.async_client`
- **THEN** 创建异步 Redis 客户端并返回

### Requirement: 基础 KV 操作
系统 SHALL 提供基础的键值存储操作，包括获取、设置、删除、检查存在、设置过期时间。

#### Scenario: Get existing key
- **WHEN** client calls `get(key)` for an existing key
- **THEN** system returns the cached value

#### Scenario: Get non-existent key
- **WHEN** client calls `get(key)` for a non-existent key
- **THEN** system returns `None`

#### Scenario: 设置带过期时间的缓存
- **WHEN** 调用 `cache.set("key", "value", ex=60)`
- **THEN** 键 "key" 被设置为 "value"，60 秒后自动过期

#### Scenario: Delete key
- **WHEN** client calls `delete(key)`
- **THEN** system removes the key from cache

#### Scenario: 删除多个缓存键
- **WHEN** 调用 `cache.delete("key1", "key2")`
- **THEN** 删除指定的键，返回成功删除的数量

#### Scenario: 检查键是否存在
- **WHEN** 调用 `cache.exists("key1", "key2")`
- **THEN** 返回存在的键数量

#### Scenario: 设置键的过期时间
- **WHEN** 调用 `cache.expire("key", 300)`
- **THEN** 键 "key" 设置为 300 秒后过期

#### Scenario: 查询键的剩余过期时间
- **WHEN** 调用 `cache.ttl("key")`
- **THEN** 返回键的剩余过期时间（秒），-1 表示永不过期，-2 表示不存在

### Requirement: 原子计数操作
系统 SHALL 提供原子递增和递减操作，用于限流、统计等场景。

#### Scenario: 原子递增计数器
- **WHEN** 调用 `cache.incr("counter")`
- **THEN** 键 "counter" 的值原子递增 1，返回新值

#### Scenario: 原子递增指定数量
- **WHEN** 调用 `cache.incr("counter", amount=5)`
- **THEN** 键 "counter" 的值原子递增 5，返回新值

#### Scenario: 原子递减计数器
- **WHEN** 调用 `cache.decr("counter", amount=3)`
- **THEN** 键 "counter" 的值原子递减 3，返回新值

#### Scenario: 不存在的键自动初始化为 0
- **WHEN** 对不存在的键调用 `cache.incr("new_key")`
- **THEN** 键自动初始化为 0 后递增，返回 1

### Requirement: 分布式锁
系统 SHALL 提供分布式锁功能，支持上下文管理器方式使用，防止并发冲突。

#### Scenario: 同步锁获取和释放
- **WHEN** 使用 `with cache.lock("my_lock", timeout=10)` 进入临界区
- **THEN** 成功获取锁，执行临界区代码，退出时自动释放锁

#### Scenario: 异步锁获取和释放
- **WHEN** 使用 `async with cache.alock("my_lock", timeout=10)` 进入临界区
- **THEN** 异步获取锁，执行临界区代码，退出时自动释放锁

#### Scenario: 锁已被占用
- **WHEN** 锁已被其他进程持有，且设置 `blocking=False`
- **THEN** 立即返回失败，不阻塞等待

#### Scenario: 锁超时自动释放
- **WHEN** 持有锁超过 `timeout` 设定时间
- **THEN** 锁自动过期释放，其他进程可获取

### Requirement: Hash 操作
系统 SHALL 提供 Redis Hash 数据结构操作，用于存储对象字段。

#### Scenario: 设置 Hash 字段
- **WHEN** 调用 `cache.hset("user:123", "name", "Alice")`
- **THEN** 在 Hash "user:123" 中设置字段 "name" 为 "Alice"

#### Scenario: 获取 Hash 字段
- **WHEN** 调用 `cache.hget("user:123", "name")`
- **THEN** 返回 Hash "user:123" 中字段 "name" 的值

#### Scenario: 获取 Hash 所有字段
- **WHEN** 调用 `cache.hgetall("user:123")`
- **THEN** 返回 Hash "user:123" 的所有字段和值的字典

#### Scenario: 删除 Hash 字段
- **WHEN** 调用 `cache.hdel("user:123", "name", "age")`
- **THEN** 删除 Hash "user:123" 中的指定字段，返回删除数量

### Requirement: 批量操作
系统 SHALL 提供批量获取和设置操作，减少网络往返次数，提高性能。

#### Scenario: 批量获取多个键
- **WHEN** 调用 `cache.mget(["key1", "key2", "key3"])`
- **THEN** 返回一个列表，包含对应键的值（不存在为 None）

#### Scenario: 批量设置多个键
- **WHEN** 调用 `cache.mset({"key1": "value1", "key2": "value2"})`
- **THEN** 一次性设置多个键值对，返回成功标志

### Requirement: 异步操作支持
系统 SHALL 为所有核心操作提供异步版本，支持 FastAPI 等异步框架。

#### Scenario: 异步获取缓存值
- **WHEN** 调用 `await cache.aget("key")`
- **THEN** 异步返回键 "key" 对应的值

#### Scenario: 异步设置缓存值
- **WHEN** 调用 `await cache.aset("key", "value", ex=60)`
- **THEN** 异步设置键值并返回成功标志

#### Scenario: 异步原子递增
- **WHEN** 调用 `await cache.aincr("counter")`
- **THEN** 异步原子递增并返回新值

### Requirement: Python 对象序列化支持
系统 SHALL 在 `set/get/aset/aget` 方法中提供 `use_pickle` 参数，支持存储和获取任意 Python 对象。

#### Scenario: 使用 pickle 存储 Python 对象
- **WHEN** 调用 `cache.set("key", python_obj, use_pickle=True)`
- **THEN** 对象通过 pickle 序列化后转为 base64 字符串存储

#### Scenario: 使用 pickle 获取 Python 对象
- **WHEN** 调用 `cache.get("key", use_pickle=True)`
- **THEN** 从 base64 字符串解码后通过 pickle 反序列化，返回原始 Python 对象

#### Scenario: 存储包含 datetime 的复杂对象
- **WHEN** 调用 `cache.set("config", {"created_at": datetime.now()}, ex=3600, use_pickle=True)`
- **THEN** 对象被完整存储，包括 datetime 等不可 JSON 序列化的类型
- **WHEN** 调用 `cache.get("config", use_pickle=True)`
- **THEN** 返回的对象中 `created_at` 仍为 datetime 类型

#### Scenario: 默认不使用 pickle
- **WHEN** 调用 `cache.set("key", "value")`（未指定 `use_pickle`）
- **THEN** 使用默认行为，不进行 pickle 序列化

#### Scenario: 异步方法支持 pickle
- **WHEN** 调用 `await cache.aset("key", python_obj, use_pickle=True)`
- **THEN** 异步存储 pickle 序列化的对象
- **WHEN** 调用 `await cache.aget("key", use_pickle=True)`
- **THEN** 异步获取并反序列化对象

### Requirement: 生命周期管理
系统 SHALL 提供 startup 和 shutdown 方法，集成到 FastAPI 生命周期，管理连接的创建和清理。

#### Scenario: 应用启动时预热连接
- **WHEN** 调用 `await cache.startup()`
- **THEN** 执行 `ping()` 测试连接，打印连接成功信息

#### Scenario: 应用关闭时清理连接
- **WHEN** 调用 `await cache.shutdown()`
- **THEN** 关闭所有 Redis 连接，释放资源，打印关闭信息

### Requirement: 连接池配置
系统 SHALL 从 settings 读取 Redis 配置，支持配置连接 URL、最大连接数、超时参数。

#### Scenario: 使用配置的 Redis URL
- **WHEN** 创建 Redis 客户端
- **THEN** 从 `settings.redis_url` 读取连接地址

#### Scenario: 使用配置的最大连接数
- **WHEN** 创建连接池
- **THEN** 从 `settings.redis_max_connections` 读取最大连接数限制

#### Scenario: 使用配置的超时参数
- **WHEN** 创建连接池
- **THEN** 设置 `socket_connect_timeout` 和 `socket_timeout` 为 5 秒

### Requirement: Redis production implementation
The system SHALL provide a `RedisClient` implementation of `BaseCacheStore` using Redis.

#### Scenario: Redis connection from settings
- **WHEN** system initializes `RedisClient`
- **THEN** it SHALL read connection URL from `settings.redis_url`

#### Scenario: Connection pooling
- **WHEN** multiple operations use the Redis client
- **THEN** system SHALL reuse connections from a connection pool

### Requirement: 测试支持
系统 SHALL 提供 `reset()` 方法，支持测试中使用 fakeredis 替换真实 Redis。

#### Scenario: 重置客户端连接
- **WHEN** 调用 `cache.reset()`
- **THEN** 清空内部的 `_client` 和 `_async_client`，下次访问重新创建

#### Scenario: 测试中使用 fakeredis
- **WHEN** 在 pytest fixture 中使用 monkeypatch 替换 `_client` 为 fakeredis
- **THEN** 测试代码使用 fakeredis，无需启动真实 Redis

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
