# Redis Cache 缓存层

Redis 缓存客户端管理，提供高性能的 KV 存储、原子计数、分布式锁等功能。

## 设计原则

- **单例模式**：类级单例，全局共享一个连接池
- **轻量封装**：封装常用操作，保留原生 API 访问能力
- **同步/异步统一**：同时支持同步和异步方法
- **测试友好**：使用 fakeredis 进行单元测试

## 快速开始

### 基本使用

```python
from boagent.core.infra.cache import RedisClient

# 使用默认配置（从 settings 读取）
cache = RedisClient()

# 设置缓存
cache.set("session:123", "active", ex=3600)

# 获取缓存
value = cache.get("session:123")

# 删除缓存
cache.delete("session:123")
```

### 自定义配置

在创建实例时可以传入配置参数覆盖 settings 默认值（仅第一次初始化生效）：

```python
# 测试环境使用不同的 Redis 实例
cache = RedisClient(
    redis_url="redis://localhost:6380/1",
    max_connections=10,
)

# 由于单例模式，后续调用返回同一实例
cache2 = RedisClient()  # 与 cache 是同一对象
```

**参数说明**：
- `redis_url`: Redis 连接 URL（默认：`settings.redis_url`）
- `max_connections`: 连接池最大连接数（默认：`settings.redis_max_connections`）

### 异步使用

```python
# 异步方法以 'a' 开头
await cache.aset("key", "value", ex=60)
value = await cache.aget("key")
await cache.adelete("key")
```

## 核心功能

### 1. 基础 KV 操作

```python
# 设置带过期时间
cache.set("key", "value", ex=60)

# 获取
value = cache.get("key")

# 检查存在
exists = cache.exists("key")

# 设置过期时间
cache.expire("key", 300)

# 查询剩余时间
ttl = cache.ttl("key")  # -1: 永不过期, -2: 不存在
```

### 2. Python 对象序列化（预开发能力）

使用 `use_pickle=True` 存储任意 Python 对象：

```python
from datetime import datetime

# 存储包含 datetime 的对象
config = {
    "name": "助手",
    "created_at": datetime.now(),
    "tools": ["search", "calculator"]
}
cache.set("agent:config:123", config, ex=3600, use_pickle=True)

# 获取时也指定 use_pickle=True
restored = cache.get("agent:config:123", use_pickle=True)
print(type(restored["created_at"]))  # <class 'datetime.datetime'>
```

**注意**：
- 仅用于内部系统，不考虑跨语言兼容
- 使用 pickle + base64 编码，兼容 `decode_responses=True`

### 3. 原子计数

```python
# 递增（键不存在时自动初始化为 0）
count = cache.incr("rate_limit:user:123")

# 递增指定数量
cache.incr("counter", amount=5)

# 递减
cache.decr("counter", amount=3)
```

**典型场景**：API 限流
```python
def check_rate_limit(user_id: str) -> bool:
    minute = datetime.now().strftime("%Y%m%d%H%M")
    key = f"rate_limit:{user_id}:{minute}"
    
    count = cache.incr(key)
    cache.expire(key, 60)
    
    return count <= 100
```

### 4. 分布式锁

```python
# 同步锁
with cache.lock("agent:publish:123", timeout=30):
    publish_agent()

# 异步锁
async with cache.alock("workspace:write", timeout=10):
    await write_to_workspace()
```

**参数**：
- `timeout`: 锁超时时间（秒），防止死锁
- `blocking`: 是否阻塞等待（默认 True）
- `blocking_timeout`: 阻塞等待超时（秒）

### 5. Hash 操作

存储对象字段，支持部分更新：

```python
# 设置字段
cache.hset("user:123", "name", "Alice")
cache.hset("user:123", "age", "30")

# 获取单个字段
name = cache.hget("user:123", "name")

# 获取所有字段
user = cache.hgetall("user:123")
# {"name": "Alice", "age": "30"}

# 删除字段
cache.hdel("user:123", "age")
```

### 6. 批量操作

```python
# 批量获取
values = cache.mget(["key1", "key2", "key3"])
# ["value1", "value2", None]

# 批量设置
cache.mset({
    "key1": "value1",
    "key2": "value2",
    "key3": "value3"
})
```

## 配置

在 `backend/.env` 中配置：

```bash
# Redis 配置
REDIS_URL=redis://127.0.0.1:6379/0
REDIS_MAX_CONNECTIONS=50
```

### 配置参数

- `REDIS_URL`: Redis 连接地址
- `REDIS_MAX_CONNECTIONS`: 最大连接数（默认 50）
  - 计算公式：workers × 并发请求 × Redis 占用时间比例 × 1.5
  - 小型应用：10-20
  - 中型应用：50-100
  - 大型应用：100-500

## 生命周期

在 `main.py` 中集成：

```python
from contextlib import asynccontextmanager
from boagent.core.infra.cache import RedisClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    cache = RedisClient()
    await cache.startup()
    
    yield
    
    # Shutdown
    await cache.shutdown()

app = FastAPI(lifespan=lifespan)
```

## 测试

### 单元测试配置

测试自动使用 `fakeredis`，无需启动真实 Redis：

```python
# tests/conftest.py 已配置
# 测试中直接使用 RedisClient 即可
def test_cache():
    cache = RedisClient()
    cache.set("key", "value")
    assert cache.get("key") == "value"
```

### 运行测试

```bash
cd backend
pytest tests/core/infra/cache/test_redis.py -v
```

## 高级用法

### 直接访问原生 API

对于未封装的功能，直接使用 `client`：

```python
# Pipeline
pipe = cache.client.pipeline()
pipe.set("key1", "value1")
pipe.set("key2", "value2")
pipe.execute()

# Set 操作
cache.client.sadd("online_users", "user:123")
cache.client.smembers("online_users")

# Sorted Set
cache.client.zadd("leaderboard", {"user:123": 9500})
cache.client.zrevrange("leaderboard", 0, 9)
```

### 业务层封装示例

```python
class RateLimiter:
    """API 限流器。"""
    
    def __init__(self):
        self.cache = RedisClient()
    
    def check_limit(self, user_id: str, limit: int = 100) -> bool:
        """检查是否超过限流。"""
        minute = datetime.now().strftime("%Y%m%d%H%M")
        key = f"rate_limit:{user_id}:{minute}"
        
        count = self.cache.incr(key)
        self.cache.expire(key, 60)
        
        return count <= limit
```

## 注意事项

1. **单例模式**：`RedisClient()` 始终返回同一个实例
2. **连接池**：自动管理，无需手动创建/关闭
3. **异步方法**：FastAPI 路由中使用 `await cache.aset()` 避免阻塞
4. **pickle 序列化**：仅用于内部系统，不跨语言共享
5. **测试隔离**：每个测试前自动重置单例和清空数据

## 性能建议

1. **使用批量操作**：减少网络往返
   ```python
   # ❌ 多次调用
   for key in keys:
       cache.get(key)
   
   # ✅ 批量获取
   cache.mget(keys)
   ```

2. **合理设置过期时间**：避免内存溢出
   ```python
   cache.set("temp_data", value, ex=3600)  # 1 小时后自动过期
   ```

3. **异步方法**：FastAPI 中优先使用异步
   ```python
   # ✅ 推荐
   value = await cache.aget("key")
   
   # ❌ 避免（会阻塞事件循环）
   value = cache.get("key")
   ```

## 故障排查

### 连接失败

```
redis.exceptions.ConnectionError: Error connecting to Redis
```

**解决方案**：
1. 检查 Redis 是否启动：`docker ps | grep redis`
2. 检查配置：`REDIS_URL` 是否正确
3. 测试连接：`redis-cli -u redis://127.0.0.1:6379/0 ping`

### 内存占用过高

**排查**：
```bash
redis-cli INFO memory
redis-cli --bigkeys
```

**优化**：
1. 设置合理的过期时间
2. 清理无用键：`cache.delete(key)`
3. 调整 `maxmemory` 和淘汰策略

## 相关文档

- [设计文档](../../../openspec/changes/implement-redis-cache/design.md)
- [功能规范](../../../openspec/changes/implement-redis-cache/specs/redis-cache/spec.md)
- [测试规范](../../../openspec/changes/implement-redis-cache/specs/redis-cache/tests.md)
