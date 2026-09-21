"""缓存存储抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any


class BaseCacheStore(ABC):
    """缓存存储抽象基类。

    业务模块可以继承此类添加业务语义方法，
    但核心的 KV、锁、计数操作在这里定义。
    """

    @abstractmethod
    def get(self, key: str) -> Any | None:
        """获取缓存值。

        Args:
            key: 缓存键

        Returns:
            缓存值，不存在返回 None
        """
        pass

    @abstractmethod
    def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
    ) -> None:
        """设置缓存值。

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒），None 表示永不过期
        """
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        """删除缓存。

        Args:
            key: 缓存键
        """
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """检查键是否存在。

        Args:
            key: 缓存键

        Returns:
            是否存在
        """
        pass

    @abstractmethod
    def incr(self, key: str, delta: int = 1) -> int:
        """递增计数，返回新值。用于限流等场景。

        Args:
            key: 缓存键
            delta: 递增量

        Returns:
            递增后的新值
        """
        pass

    @abstractmethod
    def acquire_lock(
        self,
        lock_key: str,
        timeout: int = 10,
    ) -> bool:
        """尝试获取分布式锁。

        Args:
            lock_key: 锁的键
            timeout: 锁超时时间（秒）

        Returns:
            是否成功获取锁
        """
        pass

    @abstractmethod
    def release_lock(self, lock_key: str) -> None:
        """释放分布式锁。

        Args:
            lock_key: 锁的键
        """
        pass
