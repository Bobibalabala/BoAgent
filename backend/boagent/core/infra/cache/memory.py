"""内存缓存客户端（测试/开发用）。"""

import time
from typing import Any

from .base import BaseCacheStore


class MemoryCacheClient(BaseCacheStore):
    """内存缓存客户端实现。

    用于测试和开发环境，无需外部依赖。
    不支持跨进程共享。
    """

    def __init__(self):
        """初始化内存缓存。"""
        self._store: dict[str, tuple[Any, float | None]] = {}
        self._locks: dict[str, float] = {}

    def get(self, key: str) -> Any | None:
        """获取缓存值。"""
        if key not in self._store:
            return None

        value, expire_at = self._store[key]

        if expire_at is not None and time.time() > expire_at:
            del self._store[key]
            return None

        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """设置缓存值。"""
        expire_at = None
        if ttl is not None:
            expire_at = time.time() + ttl

        self._store[key] = (value, expire_at)

    def delete(self, key: str) -> None:
        """删除缓存。"""
        if key in self._store:
            del self._store[key]

    def exists(self, key: str) -> bool:
        """检查键是否存在。"""
        return self.get(key) is not None

    def incr(self, key: str, delta: int = 1) -> int:
        """递增计数。"""
        current = self.get(key)
        if current is None:
            current = 0
        else:
            current = int(current)

        new_value = current + delta
        self.set(key, new_value)
        return new_value

    def acquire_lock(self, lock_key: str, timeout: int = 10) -> bool:
        """尝试获取分布式锁（简单实现）。"""
        now = time.time()

        if lock_key in self._locks:
            if now < self._locks[lock_key]:
                return False
            del self._locks[lock_key]

        self._locks[lock_key] = now + timeout
        return True

    def release_lock(self, lock_key: str) -> None:
        """释放分布式锁。"""
        if lock_key in self._locks:
            del self._locks[lock_key]
