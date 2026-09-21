## Context

BoAgent 作为 Agent 平台，需要高性能缓存支持以下场景：
- **对话执行**：Agent 配置、模型 API Key 缓存，避免高频查库
- **限流控制**：API 请求计数，每用户/每分钟限流
- **会话管理**：WebSocket 会话状态缓存
- **分布式锁**：Agent 发布互斥、工作区文件写入互斥

当前 `core/infra/cache/` 目录已有框架：
- `base.py`：定义了 `BaseCacheStore` 抽象基类
- `redis.py`：空骨架，待实现
- `memory.py`：内存实现（测试用）

经过探索讨论，决定简化设计：
- **去掉 `BaseCacheStore` 抽象层**：Redis 功能丰富，强行抽象会限制使用，且实际不太可能切换缓存实现
- **去掉 `MemoryCacheClient`**：用第三方 `fakeredis` 库替代，无需自己维护
- **直接封装 redis-py**：轻量封装类，保留原生 API 的灵活性

## Goals / Non-Goals

**Goals:**
- 提供全局唯一的 `RedisClient` 单例，避免多连接池浪费
- 封装常用操作（KV、计数、锁、Hash、批量），统一同步/异步 API
- 集成到 FastAPI 生命周期，管理连接创建和清理
- 测试支持 `fakeredis`，无需启动真实 Redis
- 连接池配置从 `settings` 读取，支持生产环境调优

**Non-Goals:**
- 不实现业务语义封装（如 RateLimiter、SessionCache），业务层自己封装
- 不支持 Memcached、Dragonfly 等其他缓存（Redis 一家独大，不做抽象）
- 不实现 Pub/Sub、Stream 等高级功能（按需后续扩展）
- 不做自动序列化/反序列化（业务层自己处理，保持灵活性）

## Decisions

### 决策 1：单例实现方式 - 类级单例（`__new__` 方法）

**选择**：在 `RedisClient` 类内部用 `__new__` 方法实现单例

**理由**：
- 单例逻辑封装在类内部，更符合 OOP 原则
- 无需模块级全局变量（`cache = RedisClient()`）
- 使用者无感知，直接 `RedisClient()` 即可
- IDE 类型提示友好

**替代方案**：
- ~~模块级单例~~：单例逻辑在外部，不够内聚
- ~~元类实现~~：稍复杂，收益不大
- ~~装饰器实现~~：类型提示有问题

**实现**：
```python
class RedisClient:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        self._client = None
        self._async_client = None
        self._initialized = True
```

---

### 决策 2：去掉抽象基类 `BaseCacheStore`

**选择**：不实现抽象基类，直接暴露 `RedisClient`

**理由**：
- **YAGNI**：实际不太可能切换缓存实现（Redis 生态成熟）
- **功能丰富**：Redis 的 Hash、Set、Sorted Set 难以抽象
- **简单性**：少一层抽象，代码更清晰
- **生态优势**：redis-py 文档完善，开发者更熟悉

**替代方案**：
- ~~保留抽象基类~~：需要维护抽象接口和多实现，增加复杂度
- ~~工厂函数~~：仍需要抽象层，问题未解决

**权衡**：与 `database` 层不同，数据库有标准 SQL 易于抽象，而 Redis 的数据结构和命令高度定制化，抽象收益小。

---

### 决策 3：测试方案 - 使用 `fakeredis`

**选择**：测试中用 `fakeredis` 替代真实 Redis

**理由**：
- **功能完整**：完整模拟 Redis 行为（TTL、原子操作、Hash、Set 等）
- **无需维护**：社区维护，不需要自己实现 `MemoryCacheClient`
- **行为一致**：与真实 Redis 行为一致，测试更可靠
- **无外部依赖**：纯 Python 实现，无需启动 Redis 服务

**替代方案**：
- ~~自己实现 MemoryCacheClient~~：需要持续维护，行为可能不一致
- ~~集成测试用真实 Redis~~：Docker 启动慢，增加 CI 复杂度

**实现**：
```python
# tests/conftest.py
import fakeredis

@pytest.fixture(autouse=True)
def mock_redis(monkeypatch):
    RedisClient._instance = None
    fake_client = fakeredis.FakeRedis(decode_responses=True)
    cache = RedisClient()
    monkeypatch.setattr(cache, "_client", fake_client)
```

---

### 决策 4：同步/异步 API 统一

**选择**：提供 `client` 和 `async_client` 两个属性，封装方法同时支持同步和异步

**理由**：
- **对齐 database 层**：`DatabaseManager` 也是同步/异步统一
- **FastAPI 友好**：路由用异步方法，避免阻塞事件循环
- **灵活性**：同步方法用于脚本、CLI，异步方法用于 Web 请求

**API 设计**：
- 同步方法：`get()`, `set()`, `incr()`, `lock()`
- 异步方法：`aget()`, `aset()`, `aincr()`, `alock()`（前缀 `a`）

**实现**：
```python
@property
def client(self) -> Redis:
    if self._client is None:
        self._client = Redis.from_url(settings.redis_url, ...)
    return self._client

@property
def async_client(self) -> AsyncRedis:
    if self._async_client is None:
        self._async_client = AsyncRedis.from_url(settings.redis_url, ...)
    return self._async_client
```

---

### 决策 5：连接池配置

**选择**：从 `settings` 读取配置，支持以下参数：
- `redis_url`：连接地址
- `redis_max_connections`：最大连接数（默认 50）
- `socket_connect_timeout`：连接超时（5 秒）
- `socket_timeout`：读写超时（5 秒）
- `retry_on_timeout`：超时重试（True）
- `decode_responses`：自动解码为字符串（True）

**理由**：
- **性能调优**：生产环境可根据负载调整 `max_connections`
- **防止卡死**：设置超时避免请求长时间等待
- **易用性**：`decode_responses=True` 自动处理编码

**默认值选择**：
- `max_connections=50`：中型应用足够（公式：workers × 并发请求 × Redis 占用时间比例）
- 超时 5 秒：Redis 通常毫秒级响应，5 秒足够兜底

---

### 决策 6：生命周期集成

**选择**：提供 `startup()` 和 `shutdown()` 方法，集成到 FastAPI `lifespan`

**理由**：
- **预热连接**：启动时 `ping()` 测试连接，快速发现配置错误
- **优雅关闭**：应用退出时关闭连接池，释放资源
- **符合 FastAPI 最佳实践**：使用 `@asynccontextmanager` 方式

**实现**：
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    cache = RedisClient()
    await cache.startup()
    yield
    await cache.shutdown()

app = FastAPI(lifespan=lifespan)
```

---

### 决策 7：封装层次 - 轻量封装

**选择**：封装常用方法，但保留直接访问 `client` 的能力

**理由**：
- **80/20 原则**：封装 80% 场景的常用方法（KV、计数、锁）
- **灵活性**：20% 特殊场景直接用 `redis_client.client.pipeline()` 等原生 API
- **避免过度封装**：不试图包装所有 Redis 命令

**封装的方法**：
- 基础 KV：`get/set/delete/exists/expire/ttl`
- 计数器：`incr/decr`
- 锁：`lock/alock`（上下文管理器）
- Hash：`hset/hget/hgetall/hdel`
- 批量：`mget/mset`

**不封装的**：
- Set 操作（`sadd/smembers`）：按需后续加
- Sorted Set（`zadd/zrange`）：按需后续加
- Pub/Sub、Stream：按需后续加
- Pipeline、Lua 脚本：直接用 `client.pipeline()`

---

### 决策 8：Python 对象序列化支持（预开发能力）

**选择**：在 `set/get/aset/aget` 方法中增加 `use_pickle` 参数（默认 `False`），支持存储任意 Python 对象

**理由**：
- **支持复杂类型**：datetime、自定义类等 JSON 无法序列化的对象
- **简化使用**：一个参数解决序列化问题，无需业务层手动处理
- **向后兼容**：默认 `False`，不影响现有行为
- **预开发能力**：提供能力但不强制使用，业务层按需选择

**实现方案**：
```python
import pickle
import base64

def set(self, key: str, value: Any, ex: int | None = None, use_pickle: bool = False):
    if use_pickle:
        # pickle 序列化后转 base64 字符串，兼容 decode_responses=True
        value = base64.b64encode(pickle.dumps(value)).decode('utf-8')
    return self.client.set(key, value, ex=ex)

def get(self, key: str, use_pickle: bool = False):
    value = self.client.get(key)
    if value is not None and use_pickle:
        # base64 解码后 pickle 反序列化
        value = pickle.loads(base64.b64decode(value))
    return value
```

**适用场景**：
- ✅ 存储包含 datetime、timedelta 等对象
- ✅ 存储自定义类实例
- ✅ 内部系统缓存（纯 Python 环境）
- ✅ 短期缓存

**不适用场景**：
- ❌ 需要跨语言读取的数据（此时用 JSON）
- ❌ 需要人工查看的数据（base64 不可读）

**说明**：
- **内部使用**：RedisClient 不对外暴露，无安全风险
- **不考虑跨语言**：明确用于 Python 对象，不需要兼容其他语言
- **不需要额外客户端**：pickle 后转 base64 字符串，兼容 `decode_responses=True`
- **版本兼容**：内部使用场景下类结构相对稳定

---

## Risks / Trade-offs

### [风险] 单例模式可能影响测试隔离
**表现**：多个测试共享同一个 `RedisClient` 实例，可能互相影响

**缓解措施**：
- 提供 `reset()` 方法清空内部状态
- 测试中用 `fakeredis`，每个测试前 `flushdb()`
- pytest fixture 中用 `monkeypatch` 替换 `_client`

---

### [风险] 去掉抽象层后无法切换实现
**表现**：如果未来真的需要切换到 Memcached 等，需要改业务代码

**缓解措施**：
- 业务代码依赖注入 `RedisClient`，而非全局导入
- 如果真需要切换，可以后续加抽象层（但概率很小）

---

### [权衡] 懒加载 vs 启动时创建连接
**选择**：懒加载（首次访问 `client` 时创建）

**权衡**：
- ✅ 避免导入时副作用
- ✅ 测试时可以不创建真实连接
- ❌ 第一个请求稍慢（约 10-50ms）

**缓解措施**：`startup()` 中主动调用 `await async_client.ping()` 预热

---

### [权衡] 自动序列化 vs 业务层处理
**选择**：不做自动序列化，业务层自己处理

**权衡**：
- ✅ 灵活性：业务层可以选择 JSON、pickle、msgpack
- ✅ 性能：避免不必要的序列化开销
- ❌ 易用性：业务层需要自己 `json.dumps()`

**建议**：业务层封装辅助函数：
```python
def cache_json(key, value, ex=None):
    cache.set(key, json.dumps(value), ex=ex)

def get_json(key):
    value = cache.get(key)
    return json.loads(value) if value else None
```

---

### [权衡] 同步/异步双 API 增加代码量
**选择**：提供同步和异步两套 API

**权衡**：
- ✅ FastAPI 路由用异步，避免阻塞
- ✅ CLI 脚本用同步，简单直接
- ❌ 代码量增加约 30%（每个方法两个版本）

**缓解措施**：只为常用操作提供异步版本（KV、计数、锁），不常用的只提供同步版本

---

## Migration Plan

### 部署步骤

1. **添加依赖**
   ```bash
   cd backend
   poetry add redis
   poetry add --group dev fakeredis
   ```

2. **添加配置**
   ```python
   # .env
   REDIS_URL=redis://localhost:6379/0
   REDIS_MAX_CONNECTIONS=50
   ```

3. **部署代码**
   - 合并 PR
   - 发布到测试环境
   - 验证 Redis 连接

4. **监控指标**
   - 连接数：Redis `INFO clients`
   - 响应时间：应用日志
   - 错误率：异常监控

### 回滚策略

- **无破坏性变更**：新增模块，不影响现有功能
- **回滚方式**：重新部署上一版本代码
- **数据影响**：缓存数据可丢失，无持久化依赖

---

## Open Questions

无未决问题。所有设计决策已在探索阶段确认。
