"""缓存层 - Redis 和内存实现。

对外导出：
- BaseCacheStore: 抽象基类
- RedisClient: Redis 实现
- MemoryCacheClient: 内存实现（测试用）
- get_cache_store(): 工厂函数，根据配置返回实例
"""

from boagent.core.config.settings import settings

from .base import BaseCacheStore
from .memory import MemoryCacheClient
from .redis import RedisClient

_cache_store: BaseCacheStore | None = None


def get_cache_store() -> BaseCacheStore:
    """获取缓存存储客户端（单例）。

    根据 settings.cache_type 返回对应实现：
    - "redis": RedisClient
    - "memory": MemoryCacheClient

    Returns:
        缓存存储客户端实例
    """
    global _cache_store

    if _cache_store is None:
        cache_type = getattr(settings, "cache_type", "redis")

        if cache_type == "redis":
            _cache_store = RedisClient(settings.redis_url)
        else:
            _cache_store = MemoryCacheClient()

    return _cache_store


__all__ = [
    "BaseCacheStore",
    "RedisClient",
    "MemoryCacheClient",
    "get_cache_store",
]
