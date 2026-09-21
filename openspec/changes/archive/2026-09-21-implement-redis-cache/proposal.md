## Why

BoAgent 作为 Agent 平台，在对话执行、限流、会话管理、分布式锁等场景需要高性能缓存支持。当前缺少统一的缓存层，导致无法支持这些高频操作。需要实现基于 Redis 的缓存层，提供 KV 存储、原子计数、分布式锁等核心能力。

## What Changes

- 新增 `core/infra/cache/` 模块，实现 Redis 缓存客户端
- 新增 `RedisClient` 类，封装 redis-py，提供统一的缓存操作接口
- 使用类级单例模式（`__new__` 方法）确保全局唯一实例
- 支持同步和异步 API（`client` 和 `async_client`）
- 提供基础 KV 操作、原子计数、分布式锁、Hash 操作、批量操作
- 集成到 FastAPI 生命周期（startup/shutdown）
- 配置 `settings.redis_url` 和 `settings.redis_max_connections`
- 测试支持 fakeredis

## Capabilities

### New Capabilities
- `redis-cache`: Redis 缓存客户端管理，包括连接池、单例、生命周期、基础操作

### Modified Capabilities
<!-- 无现有能力需要修改 -->

## Impact

**新增文件**：
- `backend/boagent/core/infra/cache/__init__.py`
- `backend/boagent/core/infra/cache/redis.py`

**修改文件**：
- `backend/boagent/core/config/settings.py`（新增 Redis 配置）
- `backend/boagent/main.py`（集成生命周期）
- `backend/pyproject.toml`（新增依赖：redis, fakeredis）

**依赖**：
- `redis>=5.0.0`（生产）
- `fakeredis>=2.20.0`（测试）

**影响系统**：
- 后端核心基础设施层
- 未来的限流、会话管理、分布式任务等模块将依赖此层
