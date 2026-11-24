"""测试 S3Client 的异步方法（使用 Mock）。"""

from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

import pytest

from boagent.core.infra.storage.s3 import S3Client


@pytest.mark.asyncio
class TestS3ClientAsync:
    """测试异步方法。"""

    @pytest.fixture
    def mock_aioboto3_session(self):
        """Mock aioboto3 Session。"""
        with patch('boagent.core.infra.storage.s3.aioboto3.Session') as mock_session_class:
            mock_session = Mock()
            mock_session_class.return_value = mock_session

            # Mock async client context manager
            mock_client = AsyncMock()
            mock_session.client.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_session.client.return_value.__aexit__ = AsyncMock(return_value=None)

            # Mock exceptions
            mock_client.exceptions = Mock()
            mock_client.exceptions.NoSuchKey = type('NoSuchKey', (Exception,), {})
            mock_client.exceptions.NoSuchBucket = type('NoSuchBucket', (Exception,), {})

            yield mock_client

    @pytest.fixture
    def client(self, mock_aioboto3_session):
        """创建测试用 S3Client。"""
        return S3Client(
            endpoint="http://localhost:9000",
            access_key="test",
            secret_key="test",
            bucket="test-bucket"
        )

    async def test_aput_success(self, client, mock_aioboto3_session):
        """测试异步上传成功。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.put_object.return_value = {}

        await client.aput("test.txt", b"content", "text/plain")

        mock_aioboto3_session.put_object.assert_called_once()
        call_args = mock_aioboto3_session.put_object.call_args[1]
        assert call_args['Bucket'] == 'test-bucket'
        assert call_args['Key'] == 'test.txt'
        assert call_args['Body'] == b'content'
        assert call_args['ContentType'] == 'text/plain'

    async def test_aput_with_metadata(self, client, mock_aioboto3_session):
        """测试异步上传带元数据。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.put_object.return_value = {}

        await client.aput("test.txt", b"content", "text/plain", metadata={'author': 'Bob'})

        call_args = mock_aioboto3_session.put_object.call_args[1]
        assert call_args['Metadata'] == {'author': 'Bob'}

    async def test_aget_success(self, client, mock_aioboto3_session):
        """测试异步下载成功。"""
        mock_aioboto3_session.head_bucket.return_value = {}

        # Mock streaming body
        mock_stream = AsyncMock()
        mock_stream.read.return_value = b'async file content'
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)

        mock_response = {'Body': mock_stream}
        mock_aioboto3_session.get_object.return_value = mock_response

        result = await client.aget("test.txt")

        assert result == b'async file content'
        mock_aioboto3_session.get_object.assert_called_once_with(
            Bucket='test-bucket',
            Key='test.txt'
        )

    async def test_aget_not_found(self, client, mock_aioboto3_session):
        """测试异步下载不存在的文件。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.get_object.side_effect = mock_aioboto3_session.exceptions.NoSuchKey()

        with pytest.raises(Exception):
            await client.aget("nonexistent.txt")

    async def test_adelete_success(self, client, mock_aioboto3_session):
        """测试异步删除成功。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.delete_object.return_value = {}

        await client.adelete("test.txt")

        mock_aioboto3_session.delete_object.assert_called_once_with(
            Bucket='test-bucket',
            Key='test.txt'
        )

    async def test_aexists_true(self, client, mock_aioboto3_session):
        """测试异步检查文件存在。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.head_object.return_value = {}

        result = await client.aexists("test.txt")

        assert result is True

    async def test_aexists_false(self, client, mock_aioboto3_session):
        """测试异步检查文件不存在。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.head_object.side_effect = mock_aioboto3_session.exceptions.NoSuchKey()

        result = await client.aexists("test.txt")

        assert result is False

    async def test_aget_metadata_success(self, client, mock_aioboto3_session):
        """测试异步获取元数据。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.head_object.return_value = {
            'ContentLength': 2048,
            'LastModified': datetime(2024, 2, 1),
            'ContentType': 'application/json',
            'ETag': '"xyz789"',
            'Metadata': {'version': '1.0'}
        }

        result = await client.aget_metadata("test.json")

        assert result['size'] == 2048
        assert result['content_type'] == 'application/json'
        assert result['etag'] == 'xyz789'
        assert result['metadata'] == {'version': '1.0'}

    async def test_alist_success(self, client, mock_aioboto3_session):
        """测试异步列出文件。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.list_objects_v2.return_value = {
            'Contents': [
                {
                    'Key': 'async1.txt',
                    'Size': 500,
                    'LastModified': datetime(2024, 3, 1),
                    'ETag': '"tag1"'
                }
            ]
        }

        result = await client.alist_objects(prefix="async/")
        assert len(result) == 1
        assert result[0]['key'] == 'async1.txt'
        assert result[0]['size'] == 500

    async def test_alist_empty(self, client, mock_aioboto3_session):
        """测试异步列出空结果。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.list_objects_v2.return_value = {}

        result = await client.alist_objects()
        assert result == []

    async def test_key_normalization_on_aput(self, client, mock_aioboto3_session):
        """测试异步上传时 key 规范化。"""
        mock_aioboto3_session.head_bucket.return_value = {}
        mock_aioboto3_session.put_object.return_value = {}

        await client.aput("//async//path//file.txt//", b"data", "text/plain")

        call_args = mock_aioboto3_session.put_object.call_args[1]
        assert call_args['Key'] == 'async/path/file.txt'

    async def test_invalid_key_raises_error_async(self, client, mock_aioboto3_session):
        """测试异步操作中无效 key 抛出异常。"""
        with pytest.raises(ValueError, match="Key cannot be empty"):
            await client.aput("", b"content", "text/plain")

        with pytest.raises(ValueError, match="path traversal"):
            await client.aget("../secret.txt")
