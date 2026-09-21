"""对象存储层 - S3/MinIO 和本地文件系统实现。

对外导出：
- BaseStorageClient: 抽象基类
- S3Client: S3/MinIO 实现
- LocalStorageClient: 本地文件系统实现（测试用）
- get_storage_client(): 工厂函数，根据配置返回实例
"""

from boagent.core.config.settings import settings
from boagent.core.infra.storage.base import BaseStorageClient
from boagent.core.infra.storage.local import LocalStorageClient
from boagent.core.infra.storage.s3 import S3Client

_storage_client: BaseStorageClient | None = None


def get_storage_client() -> BaseStorageClient:
    """获取对象存储客户端（单例）。

    根据 settings.storage_type 返回对应实现：
    - "s3": S3Client
    - "local": LocalStorageClient

    Returns:
        对象存储客户端实例
    """
    global _storage_client

    if _storage_client is None:
        storage_type = getattr(settings, "storage_type", "s3")

        if storage_type == "s3":
            _storage_client = S3Client(
                endpoint=settings.s3_endpoint,
                access_key=settings.s3_access_key,
                secret_key=settings.s3_secret_key,
                bucket=settings.s3_bucket,
            )
        else:
            _storage_client = LocalStorageClient()

    return _storage_client


__all__ = [
    "BaseStorageClient",
    "S3Client",
    "LocalStorageClient",
    "get_storage_client",
]
