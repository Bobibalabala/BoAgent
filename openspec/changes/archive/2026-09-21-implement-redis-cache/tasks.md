## 1. 准备工作

- [x] 1.1 删除 `backend/boagent/core/infra/cache/base.py`（去掉抽象基类）
- [x] 1.2 删除 `backend/boagent/core/infra/cache/memory.py`（用 fakeredis 替代）
- [x] 1.3 添加依赖到 `backend/pyproject.toml`：`redis>=5.0.0`
- [x] 1.4 添加开发依赖到 `backend/pyproject.toml`：`fakeredis>=2.20.0`
- [x] 1.5 在 `backend/boagent/core/config/settings.py` 添加 Redis 配置字段

## 2. 实现 RedisClient 类

- [x] 2.1 在 `backend/boagent/core/infra/cache/redis.py` 实现 `RedisClient` 类骨架
- [x] 2.2 实现单例模式（`__new__` 方法和 `__init__` 防重复初始化）
- [x] 2.3 实现 `client` 属性（同步客户端懒加载）
- [x] 2.4 实现 `async_client` 属性（异步客户端懒加载）
- [x] 2.5 实现基础 KV 操作（`get/set/delete/exists/expire/ttl`），`get/set` 增加 `use_pickle` 参数
- [x] 2.6 实现 pickle 序列化辅助（pickle + base64 编解码）
- [x] 2.7 实现原子计数操作（`incr/decr`）
- [x] 2.8 实现分布式锁（`lock` 上下文管理器）
- [x] 2.9 实现 Hash 操作（`hset/hget/hgetall/hdel`）
- [x] 2.10 实现批量操作（`mget/mset`）
- [x] 2.11 实现异步方法（`aget/aset/adelete/aincr/alock`），`aget/aset` 增加 `use_pickle` 参数
- [x] 2.12 实现生命周期方法（`startup/shutdown`）
- [x] 2.13 实现 `reset` 方法（测试用）

## 3. 导出接口

- [x] 3.1 更新 `backend/boagent/core/infra/cache/__init__.py` 导出 `RedisClient`
- [x] 3.2 确保只导出 `RedisClient` 类（去掉其他导出）

## 4. FastAPI 集成

- [x] 4.1 在 `backend/boagent/main.py` 创建 `lifespan` 上下文管理器
- [x] 4.2 在 `lifespan` 中调用 `cache.startup()` 和 `cache.shutdown()`
- [x] 4.3 将 `lifespan` 传递给 `FastAPI(lifespan=lifespan)`

## 5. 配置文件

- [x] 5.1 在 `.env.example` 添加 Redis 配置示例
- [x] 5.2 更新 `docs/stack.md` 添加 Redis 技术栈说明（如果需要）

## 6. 测试配置

- [x] 6.1 在 `backend/tests/conftest.py` 添加 `mock_redis` fixture
- [x] 6.2 配置 fixture 使用 `fakeredis.FakeRedis` 替换真实客户端
- [x] 6.3 确保 fixture 在每个测试前重置 `RedisClient._instance`

## 7. 单元测试

- [x] 7.1 创建 `backend/tests/core/infra/cache/test_redis.py`
- [x] 7.2 测试单例模式（多次实例化返回同一对象）
- [x] 7.3 测试基础 KV 操作（set/get/delete/exists/expire/ttl）
- [x] 7.4 测试 pickle 序列化（存储和获取 Python 对象，包括 datetime）
- [x] 7.5 测试原子计数（incr/decr，包括不存在键的情况）
- [x] 7.6 测试分布式锁（lock 上下文管理器）
- [x] 7.7 测试 Hash 操作（hset/hget/hgetall/hdel）
- [x] 7.8 测试批量操作（mget/mset）
- [x] 7.9 测试异步方法（aget/aset/aincr，包括 pickle）
- [x] 7.10 测试生命周期（startup/shutdown）

## 8. 文档更新

- [x] 8.1 创建 `backend/boagent/core/infra/cache/cache.md` 文档
- [x] 8.2 文档中说明 `RedisClient` 使用方式、配置参数、测试方法
- [x] 8.3 更新 `docs/architecture.md` 中 cache 层的描述（如果需要）
- [x] 8.4 更新 `backend/boagent/core/infra/infra.md` 中 cache 部分的状态（TODO → 已完成）

## 9. 代码检查

- [x] 9.1 运行 `python3 scripts/check_imports.py` 检查导入路径
- [x] 9.2 运行测试套件确保所有测试通过
- [x] 9.3 检查代码格式（如果项目有 linter 配置）

## 10. 验证

- [x] 10.1 本地启动 Redis（`docker run -p 6379:6379 redis:7-alpine`）
- [x] 10.2 启动应用，验证启动日志显示 "✓ Redis connected"
- [x] 10.3 手动测试缓存操作（Python REPL 或简单脚本）
- [x] 10.4 验证应用关闭时日志显示 "✓ Redis closed"
