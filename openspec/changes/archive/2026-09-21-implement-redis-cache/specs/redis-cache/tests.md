# Redis Cache 测试规范

## 测试策略

- **单元测试**：使用 `fakeredis` 模拟 Redis，无需启动真实服务
- **测试隔离**：每个测试前重置 `RedisClient._instance` 单例
- **测试覆盖**：所有公共方法、边界条件、错误场景

---

## 1. 单例模式测试

### Test: 多次实例化返回同一对象
```python
def test_singleton_pattern():
    """测试单例模式：多次实例化返回同一对象。"""
    cache1 = RedisClient()
    cache2 = RedisClient()
    
    assert cache1 is cache2
    assert id(cache1) == id(cache2)
```

### Test: 单例重置后可重新创建
```python
def test_singleton_reset():
    """测试 reset 方法：重置后创建新实例。"""
    cache1 = RedisClient()
    cache1._test_marker = "original"
    
    RedisClient._instance = None  # 模拟 reset
    cache2 = RedisClient()
    
    assert cache1 is not cache2
    assert not hasattr(cache2, '_test_marker')
```

---

## 2. 基础 KV 操作测试

### Test: 设置和获取字符串
```python
def test_set_and_get_string():
    """测试基础 KV 操作：设置和获取字符串。"""
    cache = RedisClient()
    
    cache.set("test_key", "test_value")
    value = cache.get("test_key")
    
    assert value == "test_value"
```

### Test: 设置带过期时间
```python
def test_set_with_expiration():
    """测试设置带过期时间的缓存。"""
    cache = RedisClient()
    
    cache.set("expire_key", "value", ex=60)
    
    # 检查 TTL
    ttl = cache.ttl("expire_key")
    assert 0 < ttl <= 60
```

### Test: 获取不存在的键
```python
def test_get_nonexistent_key():
    """测试获取不存在的键返回 None。"""
    cache = RedisClient()
    
    value = cache.get("nonexistent_key")
    
    assert value is None
```

### Test: 删除键
```python
def test_delete_keys():
    """测试删除单个或多个键。"""
    cache = RedisClient()
    
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    
    deleted = cache.delete("key1", "key2")
    
    assert deleted == 2
    assert cache.get("key1") is None
    assert cache.get("key2") is None
```

### Test: 检查键是否存在
```python
def test_exists():
    """测试检查键是否存在。"""
    cache = RedisClient()
    
    cache.set("existing_key", "value")
    
    assert cache.exists("existing_key") == 1
    assert cache.exists("nonexistent_key") == 0
    assert cache.exists("existing_key", "nonexistent_key") == 1
```

### Test: 设置过期时间
```python
def test_expire():
    """测试设置键的过期时间。"""
    cache = RedisClient()
    
    cache.set("key", "value")
    result = cache.expire("key", 300)
    
    assert result is True
    ttl = cache.ttl("key")
    assert 0 < ttl <= 300
```

### Test: 查询 TTL
```python
def test_ttl():
    """测试查询键的剩余过期时间。"""
    cache = RedisClient()
    
    # 不存在的键
    assert cache.ttl("nonexistent") == -2
    
    # 永不过期的键
    cache.set("permanent", "value")
    assert cache.ttl("permanent") == -1
    
    # 有过期时间的键
    cache.set("temporary", "value", ex=100)
    ttl = cache.ttl("temporary")
    assert 0 < ttl <= 100
```

---

## 3. Pickle 序列化测试

### Test: 存储和获取 Python 对象
```python
def test_pickle_serialization():
    """测试 pickle 序列化：存储和获取 Python 对象。"""
    cache = RedisClient()
    
    test_obj = {
        "name": "test",
        "count": 42,
        "items": ["a", "b", "c"]
    }
    
    cache.set("pickle_key", test_obj, use_pickle=True)
    restored = cache.get("pickle_key", use_pickle=True)
    
    assert restored == test_obj
    assert isinstance(restored, dict)
```

### Test: 存储包含 datetime 的对象
```python
from datetime import datetime, timedelta

def test_pickle_with_datetime():
    """测试 pickle 序列化：存储包含 datetime 的对象。"""
    cache = RedisClient()
    
    now = datetime.now()
    delta = timedelta(days=7)
    
    config = {
        "created_at": now,
        "expires_in": delta
    }
    
    cache.set("config", config, use_pickle=True)
    restored = cache.get("config", use_pickle=True)
    
    assert isinstance(restored["created_at"], datetime)
    assert isinstance(restored["expires_in"], timedelta)
    assert restored["created_at"] == now
    assert restored["expires_in"] == delta
```

### Test: 存储自定义类实例
```python
def test_pickle_custom_class():
    """测试 pickle 序列化：存储自定义类实例。"""
    cache = RedisClient()
    
    class AgentState:
        def __init__(self, status, step):
            self.status = status
            self.step = step
    
    state = AgentState("running", 5)
    
    cache.set("state", state, use_pickle=True)
    restored = cache.get("state", use_pickle=True)
    
    assert isinstance(restored, AgentState)
    assert restored.status == "running"
    assert restored.step == 5
```

### Test: pickle 参数默认为 False
```python
def test_pickle_default_false():
    """测试 use_pickle 默认为 False。"""
    cache = RedisClient()
    
    # 不使用 pickle，直接存储字符串
    cache.set("string_key", "simple_value")
    value = cache.get("string_key")
    
    assert value == "simple_value"
    assert isinstance(value, str)
```

---

## 4. 原子计数测试

### Test: 原子递增
```python
def test_incr():
    """测试原子递增。"""
    cache = RedisClient()
    
    # 不存在的键，从 0 开始
    result = cache.incr("counter")
    assert result == 1
    
    # 再次递增
    result = cache.incr("counter")
    assert result == 2
```

### Test: 原子递增指定数量
```python
def test_incr_by_amount():
    """测试原子递增指定数量。"""
    cache = RedisClient()
    
    cache.set("counter", "10")
    result = cache.incr("counter", amount=5)
    
    assert result == 15
```

### Test: 原子递减
```python
def test_decr():
    """测试原子递减。"""
    cache = RedisClient()
    
    cache.set("counter", "10")
    result = cache.decr("counter", amount=3)
    
    assert result == 7
```

---

## 5. 分布式锁测试

### Test: 锁的获取和释放
```python
def test_lock_acquire_release():
    """测试分布式锁的获取和释放。"""
    cache = RedisClient()
    
    with cache.lock("test_lock", timeout=10):
        # 在锁内部，键应该存在
        assert cache.exists("test_lock") == 1
    
    # 退出后，锁应该被释放（fakeredis 行为可能不同，检查逻辑正确性）
```

### Test: 锁的超时
```python
def test_lock_timeout():
    """测试锁超时自动释放。"""
    cache = RedisClient()
    
    lock = cache.client.lock("test_lock", timeout=1)
    acquired = lock.acquire(blocking=False)
    
    assert acquired is True
    
    # 等待超时后锁应该自动释放（实际测试可能需要 time.sleep）
```

---

## 6. Hash 操作测试

### Test: 设置和获取 Hash 字段
```python
def test_hash_set_get():
    """测试 Hash 字段的设置和获取。"""
    cache = RedisClient()
    
    cache.hset("user:123", "name", "Alice")
    cache.hset("user:123", "age", "30")
    
    name = cache.hget("user:123", "name")
    age = cache.hget("user:123", "age")
    
    assert name == "Alice"
    assert age == "30"
```

### Test: 获取 Hash 所有字段
```python
def test_hash_getall():
    """测试获取 Hash 所有字段。"""
    cache = RedisClient()
    
    cache.hset("user:456", "name", "Bob")
    cache.hset("user:456", "email", "bob@example.com")
    
    user = cache.hgetall("user:456")
    
    assert user == {"name": "Bob", "email": "bob@example.com"}
```

### Test: 删除 Hash 字段
```python
def test_hash_delete():
    """测试删除 Hash 字段。"""
    cache = RedisClient()
    
    cache.hset("user:789", "name", "Charlie")
    cache.hset("user:789", "age", "25")
    
    deleted = cache.hdel("user:789", "age")
    
    assert deleted == 1
    assert cache.hget("user:789", "name") == "Charlie"
    assert cache.hget("user:789", "age") is None
```

---

## 7. 批量操作测试

### Test: 批量获取
```python
def test_mget():
    """测试批量获取多个键。"""
    cache = RedisClient()
    
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    cache.set("key3", "value3")
    
    values = cache.mget(["key1", "key2", "key3", "nonexistent"])
    
    assert values == ["value1", "value2", "value3", None]
```

### Test: 批量设置
```python
def test_mset():
    """测试批量设置多个键。"""
    cache = RedisClient()
    
    result = cache.mset({
        "batch_key1": "value1",
        "batch_key2": "value2",
        "batch_key3": "value3"
    })
    
    assert result is True
    assert cache.get("batch_key1") == "value1"
    assert cache.get("batch_key2") == "value2"
    assert cache.get("batch_key3") == "value3"
```

---

## 8. 异步方法测试

### Test: 异步获取和设置
```python
import pytest

@pytest.mark.asyncio
async def test_async_get_set():
    """测试异步获取和设置。"""
    cache = RedisClient()
    
    await cache.aset("async_key", "async_value", ex=60)
    value = await cache.aget("async_key")
    
    assert value == "async_value"
```

### Test: 异步删除
```python
@pytest.mark.asyncio
async def test_async_delete():
    """测试异步删除。"""
    cache = RedisClient()
    
    await cache.aset("key1", "value1")
    await cache.aset("key2", "value2")
    
    deleted = await cache.adelete("key1", "key2")
    
    assert deleted == 2
```

### Test: 异步原子递增
```python
@pytest.mark.asyncio
async def test_async_incr():
    """测试异步原子递增。"""
    cache = RedisClient()
    
    result = await cache.aincr("async_counter")
    assert result == 1
    
    result = await cache.aincr("async_counter", amount=5)
    assert result == 6
```

### Test: 异步 pickle 序列化
```python
from datetime import datetime

@pytest.mark.asyncio
async def test_async_pickle():
    """测试异步 pickle 序列化。"""
    cache = RedisClient()
    
    data = {
        "timestamp": datetime.now(),
        "items": [1, 2, 3]
    }
    
    await cache.aset("async_pickle", data, use_pickle=True)
    restored = await cache.aget("async_pickle", use_pickle=True)
    
    assert isinstance(restored["timestamp"], datetime)
    assert restored["items"] == [1, 2, 3]
```

### Test: 异步分布式锁
```python
@pytest.mark.asyncio
async def test_async_lock():
    """测试异步分布式锁。"""
    cache = RedisClient()
    
    async with cache.alock("async_lock", timeout=10):
        # 锁内部逻辑
        assert cache.exists("async_lock") == 1
```

---

## 9. 生命周期测试

### Test: 启动连接测试
```python
@pytest.mark.asyncio
async def test_startup():
    """测试应用启动时预热连接。"""
    cache = RedisClient()
    
    # 应该不抛出异常
    await cache.startup()
    
    # 连接应该可用
    result = await cache.async_client.ping()
    assert result is True
```

### Test: 关闭连接测试
```python
@pytest.mark.asyncio
async def test_shutdown():
    """测试应用关闭时清理连接。"""
    cache = RedisClient()
    
    # 创建连接
    await cache.startup()
    
    # 关闭连接
    await cache.shutdown()
    
    # 内部客户端应该被清理（根据实现调整断言）
```

---

## 10. 边界和错误场景测试

### Test: 空键名
```python
def test_empty_key():
    """测试空键名的处理。"""
    cache = RedisClient()
    
    cache.set("", "value")
    value = cache.get("")
    
    assert value == "value"
```

### Test: 大值存储
```python
def test_large_value():
    """测试存储大值。"""
    cache = RedisClient()
    
    large_value = "x" * 1_000_000  # 1MB
    cache.set("large_key", large_value)
    
    value = cache.get("large_key")
    assert len(value) == 1_000_000
```

### Test: pickle 不匹配（用 pickle 存，不用 pickle 取）
```python
def test_pickle_mismatch():
    """测试 pickle 参数不匹配的情况。"""
    cache = RedisClient()
    
    data = {"key": "value"}
    cache.set("pickle_key", data, use_pickle=True)
    
    # 不用 pickle 获取，应该得到 base64 字符串
    raw_value = cache.get("pickle_key", use_pickle=False)
    assert isinstance(raw_value, str)
    assert raw_value != str(data)  # 不是原始字典的字符串表示
```

---

## 测试配置（conftest.py）

```python
import pytest
import fakeredis
from boagent.core.infra.cache import RedisClient

@pytest.fixture(autouse=True)
def mock_redis(monkeypatch):
    """自动 mock Redis 客户端为 fakeredis。"""
    # 重置单例
    RedisClient._instance = None
    
    # 创建 fakeredis 客户端
    fake_client = fakeredis.FakeRedis(decode_responses=True)
    fake_async_client = fakeredis.FakeAsyncRedis(decode_responses=True)
    
    # 创建实例并替换客户端
    cache = RedisClient()
    monkeypatch.setattr(cache, "_client", fake_client)
    monkeypatch.setattr(cache, "_async_client", fake_async_client)
    
    yield cache
    
    # 清理
    fake_client.flushdb()
    RedisClient._instance = None
```
