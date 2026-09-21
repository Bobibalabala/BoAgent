"""Redis 缓存客户端管理。"""

import base64
import pickle
from contextlib import asynccontextmanager, contextmanager
from typing import Any

from redis import Redis
from redis.asyncio import Redis as AsyncRedis

from boagent.core.config import settings


class RedisClient:
    """Redis 缓存管理器（单例）。

    使用 __new__ 实现单例模式，无论实例化多少次，
    都返回同一个实例。第一次初始化时可以传入配置参数
    覆盖 settings 默认值。
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        """确保只创建一个实例。"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        redis_url: str | None = None,
        max_connections: int | None = None,
    ):
        """初始化（只执行一次）。

        Args:
            redis_url: Redis 连接 URL（默认使用 settings.redis_url）
            max_connections: 最大连接数（默认使用 settings.redis_max_connections）
        """
        # 防止重复初始化
        if hasattr(self, '_initialized'):
            return

        # 存储配置，使用传入值或 settings 默认值
        self._redis_url = redis_url or settings.redis_url
        self._max_connections = max_connections or settings.redis_max_connections

        self._client: Redis | None = None
        self._async_client: AsyncRedis | None = None
        self._initialized = True

    # ==================== 连接管理 ====================

    @property
    def client(self) -> Redis:
        """获取同步 Redis 客户端（懒加载）。"""
        if self._client is None:
            self._client = Redis.from_url(
                self._redis_url,
                max_connections=self._max_connections,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )
        return self._client

    @property
    def async_client(self) -> AsyncRedis:
        """获取异步 Redis 客户端（懒加载）。"""
        if self._async_client is None:
            self._async_client = AsyncRedis.from_url(
                self._redis_url,
                max_connections=self._max_connections,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
        return self._async_client

    # ==================== 序列化辅助 ====================

    def _serialize(self, value: Any) -> str:
        """pickle 序列化后转 base64 字符串。"""
        return base64.b64encode(pickle.dumps(value)).decode('utf-8')

    def _deserialize(self, value: str) -> Any:
        """base64 解码后 pickle 反序列化。"""
        return pickle.loads(base64.b64decode(value))

    # ==================== 基础 KV 操作（同步） ====================

    def get(self, key: str, use_pickle: bool = False) -> Any | None:
        """获取缓存值。

        Args:
            key: 缓存键
            use_pickle: 是否使用 pickle 反序列化（默认 False）

        Returns:
            缓存值，不存在返回 None
        """
        value = self.client.get(key)
        if value is not None and use_pickle:
            value = self._deserialize(value)
        return value

    def set(
        self,
        key: str,
        value: Any,
        ex: int | None = None,
        use_pickle: bool = False,
    ) -> bool:
        """设置缓存值。

        Args:
            key: 缓存键
            value: 缓存值
            ex: 过期时间（秒）
            use_pickle: 是否使用 pickle 序列化 Python 对象（默认 False）

        Returns:
            是否成功
        """
        if use_pickle:
            value = self._serialize(value)
        return self.client.set(key, value, ex=ex)

    def delete(self, *keys: str) -> int:
        """删除一个或多个键。

        Args:
            keys: 缓存键

        Returns:
            成功删除的数量
        """
        return self.client.delete(*keys)

    def exists(self, *keys: str) -> int:
        """检查键是否存在。

        Args:
            keys: 缓存键

        Returns:
            存在的键数量
        """
        return self.client.exists(*keys)

    def expire(self, key: str, seconds: int) -> bool:
        """设置键的过期时间。

        Args:
            key: 缓存键
            seconds: 过期时间（秒）

        Returns:
            是否成功
        """
        return self.client.expire(key, seconds)

    def ttl(self, key: str) -> int:
        """获取键的剩余过期时间。

        Args:
            key: 缓存键

        Returns:
            剩余时间（秒），-1 表示永不过期，-2 表示不存在
        """
        return self.client.ttl(key)

    # ==================== 计数器 ====================

    def incr(self, key: str, amount: int = 1) -> int:
        """原子递增。

        Args:
            key: 缓存键
            amount: 递增量

        Returns:
            递增后的新值
        """
        return self.client.incr(key, amount)

    def decr(self, key: str, amount: int = 1) -> int:
        """原子递减。

        Args:
            key: 缓存键
            amount: 递减量

        Returns:
            递减后的新值
        """
        return self.client.decr(key, amount)

    # ==================== 分布式锁 ====================

    @contextmanager
    def lock(
        self,
        key: str,
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: float | None = None,
    ):
        """分布式锁上下文管理器。

        Args:
            key: 锁的键
            timeout: 锁超时时间（秒）
            blocking: 是否阻塞等待
            blocking_timeout: 阻塞等待超时（秒）

        Example:
            with cache.lock("agent:publish:123", timeout=30):
                publish_agent()
        """
        lock = self.client.lock(
            key,
            timeout=timeout,
            blocking=blocking,
            blocking_timeout=blocking_timeout,
        )
        lock.acquire()
        try:
            yield lock
        finally:
            lock.release()

    # ==================== Hash 操作 ====================

    def hset(self, name: str, key: str, value: Any) -> int:
        """设置 Hash 字段。

        Args:
            name: Hash 名称
            key: 字段名
            value: 字段值

        Returns:
            新增字段数量
        """
        return self.client.hset(name, key, value)

    def hget(self, name: str, key: str) -> str | None:
        """获取 Hash 字段。

        Args:
            name: Hash 名称
            key: 字段名

        Returns:
            字段值，不存在返回 None
        """
        return self.client.hget(name, key)

    def hgetall(self, name: str) -> dict[str, str]:
        """获取 Hash 所有字段。

        Args:
            name: Hash 名称

        Returns:
            所有字段和值的字典
        """
        return self.client.hgetall(name)

    def hdel(self, name: str, *keys: str) -> int:
        """删除 Hash 字段。

        Args:
            name: Hash 名称
            keys: 字段名

        Returns:
            删除的字段数量
        """
        return self.client.hdel(name, *keys)

    # ==================== 批量操作 ====================

    def mget(self, keys: list[str]) -> list[str | None]:
        """批量获取。

        Args:
            keys: 缓存键列表

        Returns:
            值列表（不存在为 None）
        """
        return self.client.mget(keys)

    def mset(self, mapping: dict[str, Any]) -> bool:
        """批量设置。

        Args:
            mapping: 键值对字典

        Returns:
            是否成功
        """
        return self.client.mset(mapping)

    # ==================== 异步方法 ====================

    async def aget(self, key: str, use_pickle: bool = False) -> Any | None:
        """异步获取缓存值。

        Args:
            key: 缓存键
            use_pickle: 是否使用 pickle 反序列化（默认 False）

        Returns:
            缓存值，不存在返回 None
        """
        value = await self.async_client.get(key)
        if value is not None and use_pickle:
            value = self._deserialize(value)
        return value

    async def aset(
        self,
        key: str,
        value: Any,
        ex: int | None = None,
        use_pickle: bool = False,
    ) -> bool:
        """异步设置缓存值。

        Args:
            key: 缓存键
            value: 缓存值
            ex: 过期时间（秒）
            use_pickle: 是否使用 pickle 序列化 Python 对象（默认 False）

        Returns:
            是否成功
        """
        if use_pickle:
            value = self._serialize(value)
        return await self.async_client.set(key, value, ex=ex)

    async def adelete(self, *keys: str) -> int:
        """异步删除键。

        Args:
            keys: 缓存键

        Returns:
            成功删除的数量
        """
        return await self.async_client.delete(*keys)

    async def aexists(self, *keys: str) -> int:
        """异步检查键是否存在。

        Args:
            keys: 缓存键

        Returns:
            存在的键数量
        """
        return await self.async_client.exists(*keys)

    async def aexpire(self, key: str, seconds: int) -> bool:
        """异步设置键的过期时间。

        Args:
            key: 缓存键
            seconds: 过期时间（秒）

        Returns:
            是否成功
        """
        return await self.async_client.expire(key, seconds)

    async def attl(self, key: str) -> int:
        """异步获取键的剩余过期时间。

        Args:
            key: 缓存键

        Returns:
            剩余时间（秒），-1 表示永不过期，-2 表示不存在
        """
        return await self.async_client.ttl(key)

    async def aincr(self, key: str, amount: int = 1) -> int:
        """异步原子递增。

        Args:
            key: 缓存键
            amount: 递增量

        Returns:
            递增后的新值
        """
        return await self.async_client.incr(key, amount)

    async def adecr(self, key: str, amount: int = 1) -> int:
        """异步原子递减。

        Args:
            key: 缓存键
            amount: 递减量

        Returns:
            递减后的新值
        """
        return await self.async_client.decr(key, amount)

    @asynccontextmanager
    async def alock(
        self,
        key: str,
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: float | None = None,
    ):
        """异步分布式锁。

        Args:
            key: 锁的键
            timeout: 锁超时时间（秒）
            blocking: 是否阻塞等待
            blocking_timeout: 阻塞等待超时（秒）

        Example:
            async with cache.alock("agent:publish:123", timeout=30):
                await publish_agent()
        """
        lock = self.async_client.lock(
            key,
            timeout=timeout,
            blocking=blocking,
            blocking_timeout=blocking_timeout,
        )
        await lock.acquire()
        try:
            yield lock
        finally:
            await lock.release()

    # ==================== 异步批量操作 ====================

    async def amget(self, keys: list[str]) -> list[str | None]:
        """异步批量获取。

        Args:
            keys: 缓存键列表

        Returns:
            值列表（不存在为 None）
        """
        return await self.async_client.mget(keys)

    async def amset(self, mapping: dict[str, Any]) -> bool:
        """异步批量设置。

        Args:
            mapping: 键值对字典

        Returns:
            是否成功
        """
        return await self.async_client.mset(mapping)

    # ==================== 异步 Hash 操作 ====================

    async def ahset(self, name: str, key: str, value: Any) -> int:
        """异步设置 Hash 字段。

        Args:
            name: Hash 名称
            key: 字段名
            value: 字段值

        Returns:
            新增字段数量
        """
        return await self.async_client.hset(name, key, value)

    async def ahget(self, name: str, key: str) -> str | None:
        """异步获取 Hash 字段。

        Args:
            name: Hash 名称
            key: 字段名

        Returns:
            字段值，不存在返回 None
        """
        return await self.async_client.hget(name, key)

    async def ahgetall(self, name: str) -> dict[str, str]:
        """异步获取 Hash 所有字段。

        Args:
            name: Hash 名称

        Returns:
            所有字段和值的字典
        """
        return await self.async_client.hgetall(name)

    async def ahdel(self, name: str, *keys: str) -> int:
        """异步删除 Hash 字段。

        Args:
            name: Hash 名称
            keys: 字段名

        Returns:
            删除的字段数量
        """
        return await self.async_client.hdel(name, *keys)

    # ==================== 生命周期 ====================

    async def startup(self) -> None:
        """应用启动时预热连接。"""
        await self.async_client.ping()
        print(f"✓ Redis connected: {self._redis_url}")

    async def shutdown(self) -> None:
        """应用关闭时清理连接。"""
        if self._async_client:
            await self._async_client.aclose()
        if self._client:
            self._client.close()
        print("✓ Redis closed")

    def reset(self) -> None:
        """重置连接（测试用）。"""
        if self._client:
            self._client.close()
        if self._async_client:
            # 异步客户端需要在事件循环中关闭
            pass
        self._client = None
        self._async_client = None
