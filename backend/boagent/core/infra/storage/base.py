"""对象存储抽象基类。"""

from abc import ABC, abstractmethod


class BaseStorageClient(ABC):
    """对象存储抽象基类。

    业务模块可以继承此类添加业务语义方法，
    但核心的上传、下载、删除操作在这里定义。
    """

    @abstractmethod
    def put_object(
        self,
        key: str,
        body: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> None:
        """上传对象。

        Args:
            key: 对象键（完整路径）
            body: 对象内容（字节）
            content_type: 内容类型（如 "image/png"）
            metadata: 可选的元数据
        """
        pass

    @abstractmethod
    def get_object(self, key: str) -> bytes:
        """下载对象。

        Args:
            key: 对象键

        Returns:
            对象内容（字节）

        Raises:
            Exception: 对象不存在时抛出异常
        """
        pass

    @abstractmethod
    def delete_object(self, key: str) -> None:
        """删除对象。

        Args:
            key: 对象键
        """
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """检查对象是否存在。

        Args:
            key: 对象键

        Returns:
            是否存在
        """
        pass
