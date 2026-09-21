"""S3/MinIO 对象存储客户端。"""

from boagent.core.infra.storage.base import BaseStorageClient


class S3Client(BaseStorageClient):
    """S3/MinIO 对象存储客户端实现。

    TODO: 实现 S3/MinIO 连接和操作。
    进程级单例，懒加载连接。
    """

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
    ):
        """初始化 S3 客户端。

        Args:
            endpoint: S3/MinIO 端点
            access_key: 访问密钥
            secret_key: 密钥
            bucket: 存储桶名称
        """
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.bucket = bucket
        self._client = None

    def _ensure_connection(self):
        """确保 S3 客户端已初始化（懒加载）。"""
        if self._client is None:
            # TODO: 实现 S3 客户端初始化
            # import boto3
            # self._client = boto3.client(
            #     's3',
            #     endpoint_url=self.endpoint,
            #     aws_access_key_id=self.access_key,
            #     aws_secret_access_key=self.secret_key,
            # )
            raise NotImplementedError("S3 client not implemented yet")

    def put_object(
        self,
        key: str,
        body: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> None:
        """上传对象。"""
        self._ensure_connection()
        # TODO: 实现
        raise NotImplementedError()

    def get_object(self, key: str) -> bytes:
        """下载对象。"""
        self._ensure_connection()
        # TODO: 实现
        raise NotImplementedError()

    def delete_object(self, key: str) -> None:
        """删除对象。"""
        self._ensure_connection()
        # TODO: 实现
        raise NotImplementedError()

    def exists(self, key: str) -> bool:
        """检查对象是否存在。"""
        self._ensure_connection()
        # TODO: 实现
        raise NotImplementedError()
