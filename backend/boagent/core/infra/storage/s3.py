"""S3/MinIO 对象存储客户端。"""

from __future__ import annotations

import logging
import re
from contextlib import asynccontextmanager
from typing import BinaryIO

import aioboto3
import boto3
from botocore.config import Config

logger = logging.getLogger(__name__)


class S3Client:
    """S3/MinIO 对象存储客户端（进程级单例）。

    功能：
    - 同步/异步双接口
    - 自动创建 bucket
    - Key 自动规范化
    - 内置重试机制
    - DEBUG 日志记录
    - 异常直接透传

    使用示例：
        # 同步
        storage = get_storage_client()
        storage.put("file.txt", b"content", "text/plain")
        data = storage.get("file.txt")

        # 异步
        await storage.aput("file.txt", b"content", "text/plain")
        data = await storage.aget("file.txt")
    """

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        region: str = "us-east-1",
        use_ssl: bool = False,
        max_retries: int = 3,
        max_pool_connections: int = 50,
        connect_timeout: int = 5,
        read_timeout: int = 60,
    ):
        self.bucket = bucket
        self._sync_client = None
        self._bucket_initialized = False

        # 客户端配置
        self._client_config = {
            'endpoint_url': endpoint,
            'aws_access_key_id': access_key,
            'aws_secret_access_key': secret_key,
            'region_name': region,
            'use_ssl': use_ssl,
        }

        # 重试和连接池配置
        self._retry_config = Config(
            retries={'max_attempts': max_retries, 'mode': 'adaptive'},
            max_pool_connections=max_pool_connections,
            connect_timeout=connect_timeout,
            read_timeout=read_timeout,
            s3={'addressing_style': 'path'},
        )

        # 异步 session（复用，避免重复创建）
        self._async_session = aioboto3.Session()

        logger.info(f"S3Client initialized: endpoint={endpoint}, bucket={bucket}, pool_size={max_pool_connections}")

    # ==================== 内部方法 ====================

    def _normalize_key(self, key: str) -> str:
        """规范化对象键。

        规则：
        1. 去除前导斜杠（S3 不允许）
        2. 去除尾部斜杠
        3. 防止路径穿越（..）
        4. 不允许空键
        5. 合并多个连续斜杠

        Args:
            key: 原始键

        Returns:
            规范化后的键

        Raises:
            ValueError: key 无效
        """
        if not key:
            raise ValueError("Key cannot be empty")

        # 去除前导和尾部斜杠
        key = key.strip('/')

        # 检查路径穿越
        if '..' in key.split('/'):
            raise ValueError(f"Invalid key (path traversal): {key}")

        # 合并多个连续斜杠
        key = re.sub(r'/+', '/', key)

        if not key:
            raise ValueError("Key cannot be empty after normalization")

        return key

    def _ensure_sync_client(self):
        """懒加载同步客户端。"""
        if self._sync_client is None:
            logger.debug("Initializing sync S3 client")
            self._sync_client = boto3.client(
                's3',
                config=self._retry_config,
                **self._client_config
            )
            self._ensure_bucket()

    def _ensure_bucket(self):
        """确保 bucket 存在，不存在则创建。"""
        if self._bucket_initialized:
            return

        try:
            # 检查 bucket 是否存在
            self._sync_client.head_bucket(Bucket=self.bucket)
            logger.debug(f"Bucket exists: {self.bucket}")
            self._bucket_initialized = True

        except self._sync_client.exceptions.NoSuchBucket:
            # Bucket 不存在，尝试创建
            logger.info(f"Bucket not found, creating: {self.bucket}")
            try:
                self._sync_client.create_bucket(Bucket=self.bucket)
                logger.info(f"Bucket created successfully: {self.bucket}")
                self._bucket_initialized = True
            except Exception as e:
                logger.warning(f"Failed to create bucket: {e}")

        except Exception as e:
            logger.warning(f"Failed to check bucket: {e}")

    @asynccontextmanager
    async def _get_async_client(self, *, ensure_bucket: bool = False):
        """获取异步 S3 客户端。"""
        async with self._async_session.client(
            's3',
            config=self._retry_config,
            **self._client_config
        ) as client:
            if ensure_bucket and not self._bucket_initialized:
                await self._ensure_bucket_async(client)
            yield client

    async def _ensure_bucket_async(self, client):
        """异步确保 bucket 存在。"""
        try:
            await client.head_bucket(Bucket=self.bucket)
            logger.debug(f"Bucket exists: {self.bucket}")
            self._bucket_initialized = True
        except Exception as exc:
            error_code = getattr(exc, 'response', {}).get('Error', {}).get('Code')
            if error_code not in {'404', 'NoSuchBucket', 'NotFound'}:
                raise
            logger.info(f"Creating bucket: {self.bucket}")
            try:
                await client.create_bucket(Bucket=self.bucket)
                logger.info(f"Bucket created: {self.bucket}")
                self._bucket_initialized = True
            except Exception as e:
                logger.warning(f"Failed to create bucket: {e}")

    # ==================== 同步方法 ====================

    def put(
        self,
        key: str,
        data: bytes | BinaryIO,
        content_type: str = 'application/octet-stream',
        metadata: dict[str, str] | None = None
    ) -> None:
        """上传文件。

        Args:
            key: 文件路径（自动规范化）
            data: 文件内容（字节或文件对象）
            content_type: MIME 类型
            metadata: 自定义元数据

        Raises:
            ValueError: key 无效
            botocore.exceptions.ClientError: S3 操作失败
        """
        normalized_key = self._normalize_key(key)
        data_size = len(data) if isinstance(data, bytes) else "unknown"
        logger.debug(f"[Storage] PUT {normalized_key} (size: {data_size})")

        self._ensure_sync_client()

        try:
            self._sync_client.put_object(
                Bucket=self.bucket,
                Key=normalized_key,
                Body=data,
                ContentType=content_type,
                Metadata=metadata or {}
            )
            logger.debug(f"[Storage] PUT success: {normalized_key}")
        except Exception as e:
            logger.error(f"[Storage] PUT failed: {normalized_key}, error: {e}")
            raise

    def get(self, key: str) -> bytes:
        """下载文件。

        Args:
            key: 文件路径

        Returns:
            文件内容（字节）

        Raises:
            ValueError: key 无效
            botocore.exceptions.ClientError: S3 操作失败
        """
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] GET {normalized_key}")

        self._ensure_sync_client()

        try:
            response = self._sync_client.get_object(
                Bucket=self.bucket,
                Key=normalized_key
            )
            data = response['Body'].read()
            logger.debug(f"[Storage] GET success: {normalized_key} (size: {len(data)})")
            return data
        except Exception as e:
            logger.error(f"[Storage] GET failed: {normalized_key}, error: {e}")
            raise

    def delete(self, key: str) -> None:
        """删除文件。

        Args:
            key: 文件路径

        Raises:
            ValueError: key 无效
            botocore.exceptions.ClientError: S3 操作失败
        """
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] DELETE {normalized_key}")

        self._ensure_sync_client()

        try:
            self._sync_client.delete_object(
                Bucket=self.bucket,
                Key=normalized_key
            )
            logger.debug(f"[Storage] DELETE success: {normalized_key}")
        except Exception as e:
            logger.error(f"[Storage] DELETE failed: {normalized_key}, error: {e}")
            raise

    def exists(self, key: str) -> bool:
        """检查文件是否存在。

        Args:
            key: 文件路径

        Returns:
            是否存在

        Raises:
            ValueError: key 无效
        """
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] EXISTS {normalized_key}")

        self._ensure_sync_client()

        try:
            self._sync_client.head_object(
                Bucket=self.bucket,
                Key=normalized_key
            )
            logger.debug(f"[Storage] EXISTS: {normalized_key} = True")
            return True
        except self._sync_client.exceptions.NoSuchKey:
            logger.debug(f"[Storage] EXISTS: {normalized_key} = False")
            return False
        except Exception as e:
            logger.error(f"[Storage] EXISTS failed: {normalized_key}, error: {e}")
            raise

    def get_metadata(self, key: str) -> dict:
        """获取文件元数据。

        Args:
            key: 文件路径

        Returns:
            {
                'size': int,
                'last_modified': datetime,
                'content_type': str,
                'etag': str,
                'metadata': dict
            }

        Raises:
            ValueError: key 无效
            botocore.exceptions.ClientError: S3 操作失败
        """
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] GET_METADATA {normalized_key}")

        self._ensure_sync_client()

        try:
            response = self._sync_client.head_object(
                Bucket=self.bucket,
                Key=normalized_key
            )
            metadata = {
                'size': response['ContentLength'],
                'last_modified': response['LastModified'],
                'content_type': response.get('ContentType', ''),
                'etag': response['ETag'].strip('"'),
                'metadata': response.get('Metadata', {})
            }
            logger.debug(f"[Storage] GET_METADATA success: {normalized_key}")
            return metadata
        except Exception as e:
            logger.error(f"[Storage] GET_METADATA failed: {normalized_key}, error: {e}")
            raise

    def list_objects(
        self,
        prefix: str = "",
        delimiter: str = "",
        max_keys: int = 1000
    ) -> list[dict]:
        """列出文件。

        Args:
            prefix: 键前缀过滤
            delimiter: 分隔符（"/" 可实现目录效果）
            max_keys: 最大返回数量

        Returns:
            [
                {
                    'key': str,
                    'size': int,
                    'last_modified': datetime,
                    'etag': str
                },
                ...
            ]
        """
        logger.debug(f"[Storage] LIST prefix={prefix}, delimiter={delimiter}, max_keys={max_keys}")

        self._ensure_sync_client()

        try:
            params = {
                'Bucket': self.bucket,
                'MaxKeys': max_keys
            }
            if prefix:
                params['Prefix'] = prefix
            if delimiter:
                params['Delimiter'] = delimiter

            response = self._sync_client.list_objects_v2(**params)

            objects = []
            for obj in response.get('Contents', []):
                objects.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag'].strip('"')
                })

            logger.debug(f"[Storage] LIST success: found {len(objects)} objects")
            return objects
        except Exception as e:
            logger.error(f"[Storage] LIST failed: error: {e}")
            raise

    # ==================== 异步方法 ====================

    async def aput(
        self,
        key: str,
        data: bytes | BinaryIO,
        content_type: str = 'application/octet-stream',
        metadata: dict[str, str] | None = None
    ) -> None:
        """上传文件（异步）。"""
        normalized_key = self._normalize_key(key)
        data_size = len(data) if isinstance(data, bytes) else "unknown"
        logger.debug(f"[Storage] APUT {normalized_key} (size: {data_size})")

        async with self._get_async_client() as client:
            try:
                await client.put_object(
                    Bucket=self.bucket,
                    Key=normalized_key,
                    Body=data,
                    ContentType=content_type,
                    Metadata=metadata or {}
                )
                logger.debug(f"[Storage] APUT success: {normalized_key}")
            except Exception as e:
                logger.error(f"[Storage] APUT failed: {normalized_key}, error: {e}")
                raise

    async def aget(self, key: str) -> bytes:
        """下载文件（异步）。"""
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] AGET {normalized_key}")

        async with self._get_async_client() as client:
            try:
                response = await client.get_object(
                    Bucket=self.bucket,
                    Key=normalized_key
                )
                async with response['Body'] as stream:
                    data = await stream.read()
                logger.debug(f"[Storage] AGET success: {normalized_key} (size: {len(data)})")
                return data
            except Exception as e:
                logger.error(f"[Storage] AGET failed: {normalized_key}, error: {e}")
                raise

    async def adelete(self, key: str) -> None:
        """删除文件（异步）。"""
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] ADELETE {normalized_key}")

        async with self._get_async_client() as client:
            try:
                await client.delete_object(
                    Bucket=self.bucket,
                    Key=normalized_key
                )
                logger.debug(f"[Storage] ADELETE success: {normalized_key}")
            except Exception as e:
                logger.error(f"[Storage] ADELETE failed: {normalized_key}, error: {e}")
                raise

    async def aexists(self, key: str) -> bool:
        """检查文件是否存在（异步）。"""
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] AEXISTS {normalized_key}")

        async with self._get_async_client() as client:
            try:
                await client.head_object(
                    Bucket=self.bucket,
                    Key=normalized_key
                )
                logger.debug(f"[Storage] AEXISTS: {normalized_key} = True")
                return True
            except client.exceptions.NoSuchKey:
                logger.debug(f"[Storage] AEXISTS: {normalized_key} = False")
                return False
            except Exception as e:
                logger.error(f"[Storage] AEXISTS failed: {normalized_key}, error: {e}")
                raise

    async def aget_metadata(self, key: str) -> dict:
        """获取文件元数据（异步）。"""
        normalized_key = self._normalize_key(key)
        logger.debug(f"[Storage] AGET_METADATA {normalized_key}")

        async with self._get_async_client() as client:
            try:
                response = await client.head_object(
                    Bucket=self.bucket,
                    Key=normalized_key
                )
                metadata = {
                    'size': response['ContentLength'],
                    'last_modified': response['LastModified'],
                    'content_type': response.get('ContentType', ''),
                    'etag': response['ETag'].strip('"'),
                    'metadata': response.get('Metadata', {})
                }
                logger.debug(f"[Storage] AGET_METADATA success: {normalized_key}")
                return metadata
            except Exception as e:
                logger.error(f"[Storage] AGET_METADATA failed: {normalized_key}, error: {e}")
                raise

    async def alist_objects(
        self,
        prefix: str = "",
        delimiter: str = "",
        max_keys: int = 1000
    ) -> list[dict]:
        """列出文件（异步）。"""
        logger.debug(f"[Storage] ALIST prefix={prefix}, delimiter={delimiter}, max_keys={max_keys}")

        async with self._get_async_client() as client:
            try:
                params = {
                    'Bucket': self.bucket,
                    'MaxKeys': max_keys
                }
                if prefix:
                    params['Prefix'] = prefix
                if delimiter:
                    params['Delimiter'] = delimiter

                response = await client.list_objects_v2(**params)

                objects = []
                for obj in response.get('Contents', []):
                    objects.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'etag': obj['ETag'].strip('"')
                    })

                logger.debug(f"[Storage] ALIST success: found {len(objects)} objects")
                return objects
            except Exception as e:
                logger.error(f"[Storage] ALIST failed: error: {e}")
                raise
