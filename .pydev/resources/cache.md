# Redis 缓存资源

> 自动生成于 2026-09-21

## RedisClient

**位置**: `boagent.core.infra.cache.RedisClient`

Redis 缓存管理器，单例模式，同时支持同步和异步操作。

```python
from boagent.core.infra.cache import RedisClient

# 初始化（自动单例）
cache = RedisClient()

# 启动连接
await cache.astartup()  # 异步
# 或
cache.startup()  # 同步
```

## 基本操作

### 异步操作（推荐）

```python
# 设置值
await cache.aset("key", "value", ex=3600)  # ex: 过期时间（秒）

# 获取值
value = await cache.aget("key")

# 删除值
await cache.adelete("key")

# 检查存在
exists = await cache.aexists("key")

# 设置过期时间
await cache.aexpire("key", 3600)

# 批量操作
await cache.amset({"key1": "value1", "key2": "value2"})
values = await cache.amget(["key1", "key2"])

# 原子递增/递减
count = await cache.aincr("counter")
count = await cache.adecr("counter")
```

### 同步操作

```python
cache.set("key", "value", ex=3600)
value = cache.get("key")
cache.delete("key")
exists = cache.exists("key")
```

## 使用规范

### 1. 优先使用异步方法

在 FastAPI 中使用异步方法避免阻塞：

```python
# ✓ 推荐
async def get_user_cache(user_id: str):
    cache = RedisClient()
    return await cache.aget(f"user:{user_id}")

# ✗ 不推荐（阻塞）
def get_user_cache(user_id: str):
    cache = RedisClient()
    return cache.get(f"user:{user_id}")
```

### 2. 合理设置过期时间

```python
# 短期缓存（5分钟）
await cache.aset("session:token", data, ex=300)

# 中期缓存（1小时）
await cache.aset("user:profile", data, ex=3600)

# 长期缓存（1天）
await cache.aset("config:app", data, ex=86400)
```

### 3. 使用命名空间

使用前缀组织 key：

```python
# 用户相关
await cache.aset(f"user:{user_id}:profile", data)
await cache.aset(f"user:{user_id}:settings", data)

# 会话相关
await cache.aset(f"session:{token}", data)

# 缓存计数
await cache.aincr(f"stats:{date}:visits")
```

### 4. 单例模式

`RedisClient` 是单例，多次实例化返回同一对象：

```python
cache1 = RedisClient()
cache2 = RedisClient()
# cache1 is cache2 => True
```

## 详细文档

实现代码：`backend/boagent/core/infra/cache/redis.py`
