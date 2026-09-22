"""Redis 缓存客户端测试。

需要先启动 Redis：
docker run -d -p 6379:6379 redis:7-alpine

或者跳过这些测试：
pytest -m "not integration"
"""

from datetime import datetime, timedelta

import pytest

from boagent.core.infra.cache import RedisClient

# 所有 Redis 测试都标记为 integration，需要真实 Redis 服务
pytestmark = pytest.mark.integration


# ==================== 单例模式测试 ====================


def test_singleton_pattern():
    """测试单例模式：多次实例化返回同一对象。"""
    cache1 = RedisClient()
    cache2 = RedisClient()

    assert cache1 is cache2
    assert id(cache1) == id(cache2)


def test_singleton_reset():
    """测试 reset 方法：重置后创建新实例。"""
    cache1 = RedisClient()
    cache1._test_marker = "original"

    RedisClient._instance = None
    cache2 = RedisClient()

    assert cache1 is not cache2
    assert not hasattr(cache2, "_test_marker")


# ==================== 基础 KV 操作测试 ====================


def test_set_and_get_string():
    """测试基础 KV 操作：设置和获取字符串。"""
    cache = RedisClient()

    cache.set("test_key", "test_value")
    value = cache.get("test_key")

    assert value == "test_value"


def test_set_with_expiration():
    """测试设置带过期时间的缓存。"""
    cache = RedisClient()

    cache.set("expire_key", "value", ex=60)

    ttl = cache.ttl("expire_key")
    assert 0 < ttl <= 60


def test_get_nonexistent_key():
    """测试获取不存在的键返回 None。"""
    cache = RedisClient()

    value = cache.get("nonexistent_key")

    assert value is None


def test_delete_keys():
    """测试删除单个或多个键。"""
    cache = RedisClient()

    cache.set("key1", "value1")
    cache.set("key2", "value2")

    deleted = cache.delete("key1", "key2")

    assert deleted == 2
    assert cache.get("key1") is None
    assert cache.get("key2") is None


def test_exists():
    """测试检查键是否存在。"""
    cache = RedisClient()

    cache.set("existing_key", "value")

    assert cache.exists("existing_key") == 1
    assert cache.exists("nonexistent_key") == 0
    assert cache.exists("existing_key", "nonexistent_key") == 1


def test_expire():
    """测试设置键的过期时间。"""
    cache = RedisClient()

    cache.set("key", "value")
    result = cache.expire("key", 300)

    assert result is True
    ttl = cache.ttl("key")
    assert 0 < ttl <= 300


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


# ==================== Pickle 序列化测试 ====================


def test_pickle_serialization():
    """测试 pickle 序列化：存储和获取 Python 对象。"""
    cache = RedisClient()

    test_obj = {
        "name": "test",
        "count": 42,
        "items": ["a", "b", "c"],
    }

    cache.set("pickle_key", test_obj, use_pickle=True)
    restored = cache.get("pickle_key", use_pickle=True)

    assert restored == test_obj
    assert isinstance(restored, dict)


def test_pickle_with_datetime():
    """测试 pickle 序列化：存储包含 datetime 的对象。"""
    cache = RedisClient()

    now = datetime.now()
    delta = timedelta(days=7)

    config = {
        "created_at": now,
        "expires_in": delta,
    }

    cache.set("config", config, use_pickle=True)
    restored = cache.get("config", use_pickle=True)

    assert isinstance(restored["created_at"], datetime)
    assert isinstance(restored["expires_in"], timedelta)
    assert restored["created_at"] == now
    assert restored["expires_in"] == delta


# 模块级别的类定义，用于 pickle 测试
class AgentState:
    def __init__(self, status, step):
        self.status = status
        self.step = step


def test_pickle_custom_class():
    """测试 pickle 序列化：存储自定义类实例。"""
    cache = RedisClient()

    state = AgentState("running", 5)

    cache.set("state", state, use_pickle=True)
    restored = cache.get("state", use_pickle=True)

    assert isinstance(restored, AgentState)
    assert restored.status == "running"
    assert restored.step == 5


def test_pickle_default_false():
    """测试 use_pickle 默认为 False。"""
    cache = RedisClient()

    cache.set("string_key", "simple_value")
    value = cache.get("string_key")

    assert value == "simple_value"
    assert isinstance(value, str)


# ==================== 原子计数测试 ====================


def test_incr():
    """测试原子递增。"""
    cache = RedisClient()

    # 不存在的键，从 0 开始
    result = cache.incr("counter")
    assert result == 1

    # 再次递增
    result = cache.incr("counter")
    assert result == 2


def test_incr_by_amount():
    """测试原子递增指定数量。"""
    cache = RedisClient()

    cache.set("counter", "10")
    result = cache.incr("counter", amount=5)

    assert result == 15


def test_decr():
    """测试原子递减。"""
    cache = RedisClient()

    cache.set("counter", "10")
    result = cache.decr("counter", amount=3)

    assert result == 7


# ==================== 分布式锁测试 ====================


@pytest.mark.skip(reason="fakeredis 不支持 Lua 脚本 (EVALSHA)")
def test_lock_acquire_release():
    """测试分布式锁的获取和释放。"""
    cache = RedisClient()

    with cache.lock("test_lock", timeout=10):
        # 在锁内部，键应该存在
        assert cache.exists("test_lock") == 1


# ==================== Hash 操作测试 ====================


def test_hash_set_get():
    """测试 Hash 字段的设置和获取。"""
    cache = RedisClient()

    cache.hset("user:123", "name", "Alice")
    cache.hset("user:123", "age", "30")

    name = cache.hget("user:123", "name")
    age = cache.hget("user:123", "age")

    assert name == "Alice"
    assert age == "30"


def test_hash_getall():
    """测试获取 Hash 所有字段。"""
    cache = RedisClient()

    cache.hset("user:456", "name", "Bob")
    cache.hset("user:456", "email", "bob@example.com")

    user = cache.hgetall("user:456")

    assert user == {"name": "Bob", "email": "bob@example.com"}


def test_hash_delete():
    """测试删除 Hash 字段。"""
    cache = RedisClient()

    cache.hset("user:789", "name", "Charlie")
    cache.hset("user:789", "age", "25")

    deleted = cache.hdel("user:789", "age")

    assert deleted == 1
    assert cache.hget("user:789", "name") == "Charlie"
    assert cache.hget("user:789", "age") is None


# ==================== 批量操作测试 ====================


def test_mget():
    """测试批量获取多个键。"""
    cache = RedisClient()

    cache.set("key1", "value1")
    cache.set("key2", "value2")
    cache.set("key3", "value3")

    values = cache.mget(["key1", "key2", "key3", "nonexistent"])

    assert values == ["value1", "value2", "value3", None]


def test_mset():
    """测试批量设置多个键。"""
    cache = RedisClient()

    result = cache.mset({
        "batch_key1": "value1",
        "batch_key2": "value2",
        "batch_key3": "value3",
    })

    assert result is True
    assert cache.get("batch_key1") == "value1"
    assert cache.get("batch_key2") == "value2"
    assert cache.get("batch_key3") == "value3"


# ==================== 异步方法测试 ====================


@pytest.mark.asyncio
async def test_async_get_set():
    """测试异步获取和设置。"""
    cache = RedisClient()

    await cache.aset("async_key", "async_value", ex=60)
    value = await cache.aget("async_key")

    assert value == "async_value"


@pytest.mark.asyncio
async def test_async_delete():
    """测试异步删除。"""
    cache = RedisClient()

    await cache.aset("key1", "value1")
    await cache.aset("key2", "value2")

    deleted = await cache.adelete("key1", "key2")

    assert deleted == 2


@pytest.mark.asyncio
async def test_async_incr():
    """测试异步原子递增。"""
    cache = RedisClient()

    result = await cache.aincr("async_counter")
    assert result == 1

    result = await cache.aincr("async_counter", amount=5)
    assert result == 6


@pytest.mark.asyncio
async def test_async_pickle():
    """测试异步 pickle 序列化。"""
    cache = RedisClient()

    data = {
        "timestamp": datetime.now(),
        "items": [1, 2, 3],
    }

    await cache.aset("async_pickle", data, use_pickle=True)
    restored = await cache.aget("async_pickle", use_pickle=True)

    assert isinstance(restored["timestamp"], datetime)
    assert restored["items"] == [1, 2, 3]


@pytest.mark.asyncio
@pytest.mark.skip(reason="fakeredis 不支持 Lua 脚本 (EVALSHA)")
async def test_async_lock():
    """测试异步分布式锁。"""
    cache = RedisClient()

    async with cache.alock("async_lock", timeout=10):
        # 锁内部逻辑
        assert cache.exists("async_lock") == 1


# ==================== 生命周期测试 ====================


@pytest.mark.asyncio
async def test_startup():
    """测试应用启动时预热连接。"""
    cache = RedisClient()

    # 应该不抛出异常
    await cache.startup()

    # 连接应该可用
    result = await cache.async_client.ping()
    assert result is True


@pytest.mark.asyncio
async def test_shutdown():
    """测试应用关闭时清理连接。"""
    cache = RedisClient()

    # 创建连接
    await cache.startup()

    # 关闭连接
    await cache.shutdown()
