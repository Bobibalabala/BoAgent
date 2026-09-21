"""对象存储模块。

提供 S3/MinIO 对象存储客户端。

使用示例：
    from boagent.core.config.settings import settings
    from boagent.core.infra.storage import S3Client

    # 创建客户端
    storage = S3Client(
        endpoint=settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket=settings.s3_bucket,
        region=settings.s3_region,
        use_ssl=settings.s3_use_ssl,
        max_retries=settings.s3_max_retries,
        max_pool_connections=settings.s3_max_pool_connections,
        connect_timeout=settings.s3_connect_timeout,
        read_timeout=settings.s3_read_timeout,
    )

    # 同步使用
    storage.put("test.txt", b"hello", "text/plain")
    data = storage.get("test.txt")

    # 异步使用
    await storage.aput("test.txt", b"hello", "text/plain")
    data = await storage.aget("test.txt")
"""

from boagent.core.infra.storage.s3 import S3Client

__all__ = ["S3Client"]
