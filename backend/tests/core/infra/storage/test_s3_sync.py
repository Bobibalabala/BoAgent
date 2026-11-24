"""测试 S3Client 的同步方法（使用 Mock）。"""

from datetime import datetime
from unittest.mock import Mock, patch

import pytest

from boagent.core.infra.storage.s3 import S3Client


class TestS3ClientSync:
    """测试同步方法。"""

    @pytest.fixture
    def mock_boto3_client(self):
        """Mock boto3 client。"""
        with patch('boto3.client') as mock_client:
            mock_s3 = Mock()
            mock_client.return_value = mock_s3

            # Mock exceptions
            mock_s3.exceptions = Mock()
            mock_s3.exceptions.NoSuchKey = type('NoSuchKey', (Exception,), {})
            mock_s3.exceptions.NoSuchBucket = type('NoSuchBucket', (Exception,), {})

            yield mock_s3

    @pytest.fixture
    def client(self, mock_boto3_client):
        """创建测试用 S3Client。"""
        return S3Client(
            endpoint="http://localhost:9000",
            access_key="test",
            secret_key="test",
            bucket="test-bucket"
        )

    def test_put_success(self, client, mock_boto3_client):
        """测试上传成功。"""
        # 准备
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.put_object.return_value = {}

        # 执行
        client.put("test.txt", b"content", "text/plain")

        # 验证
        mock_boto3_client.put_object.assert_called_once()
        call_args = mock_boto3_client.put_object.call_args[1]
        assert call_args['Bucket'] == 'test-bucket'
        assert call_args['Key'] == 'test.txt'
        assert call_args['Body'] == b'content'
        assert call_args['ContentType'] == 'text/plain'

    def test_put_with_metadata(self, client, mock_boto3_client):
        """测试上传带元数据。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.put_object.return_value = {}

        client.put("test.txt", b"content", "text/plain", metadata={'author': 'Alice'})

        call_args = mock_boto3_client.put_object.call_args[1]
        assert call_args['Metadata'] == {'author': 'Alice'}

    def test_get_success(self, client, mock_boto3_client):
        """测试下载成功。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_response = {
            'Body': Mock(read=Mock(return_value=b'file content'))
        }
        mock_boto3_client.get_object.return_value = mock_response

        result = client.get("test.txt")

        assert result == b'file content'
        mock_boto3_client.get_object.assert_called_once_with(
            Bucket='test-bucket',
            Key='test.txt'
        )

    def test_get_not_found(self, client, mock_boto3_client):
        """测试下载不存在的文件。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.get_object.side_effect = mock_boto3_client.exceptions.NoSuchKey()

        with pytest.raises(Exception):
            client.get("nonexistent.txt")

    def test_delete_success(self, client, mock_boto3_client):
        """测试删除成功。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.delete_object.return_value = {}

        client.delete("test.txt")

        mock_boto3_client.delete_object.assert_called_once_with(
            Bucket='test-bucket',
            Key='test.txt'
        )

    def test_exists_true(self, client, mock_boto3_client):
        """测试文件存在。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.head_object.return_value = {}

        result = client.exists("test.txt")

        assert result is True
        mock_boto3_client.head_object.assert_called_once_with(
            Bucket='test-bucket',
            Key='test.txt'
        )

    def test_exists_false(self, client, mock_boto3_client):
        """测试文件不存在。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.head_object.side_effect = mock_boto3_client.exceptions.NoSuchKey()

        result = client.exists("test.txt")

        assert result is False

    def test_get_metadata_success(self, client, mock_boto3_client):
        """测试获取元数据成功。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.head_object.return_value = {
            'ContentLength': 1024,
            'LastModified': datetime(2024, 1, 1),
            'ContentType': 'text/plain',
            'ETag': '"abc123"',
            'Metadata': {'author': 'Alice'}
        }

        result = client.get_metadata("test.txt")

        assert result['size'] == 1024
        assert result['last_modified'] == datetime(2024, 1, 1)
        assert result['content_type'] == 'text/plain'
        assert result['etag'] == 'abc123'
        assert result['metadata'] == {'author': 'Alice'}

    def test_list_success(self, client, mock_boto3_client):
        """测试列出文件。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.list_objects_v2.return_value = {
            'Contents': [
                {
                    'Key': 'file1.txt',
                    'Size': 100,
                    'LastModified': datetime(2024, 1, 1),
                    'ETag': '"etag1"'
                },
                {
                    'Key': 'file2.txt',
                    'Size': 200,
                    'LastModified': datetime(2024, 1, 2),
                    'ETag': '"etag2"'
                }
            ]
        }

        result = client.list_objects(prefix="workspace/")

        assert len(result) == 2
        assert result[0]['key'] == 'file1.txt'
        assert result[0]['size'] == 100
        assert result[1]['key'] == 'file2.txt'

    def test_list_empty(self, client, mock_boto3_client):
        """测试列出空结果。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.list_objects_v2.return_value = {}

        result = client.list_objects()

        assert result == []

    def test_bucket_auto_create(self, client, mock_boto3_client):
        """测试自动创建 bucket。"""
        mock_boto3_client.head_bucket.side_effect = mock_boto3_client.exceptions.NoSuchBucket()
        mock_boto3_client.create_bucket.return_value = {}
        mock_boto3_client.put_object.return_value = {}

        client.put("test.txt", b"content", "text/plain")

        mock_boto3_client.create_bucket.assert_called_once_with(Bucket='test-bucket')
        mock_boto3_client.put_object.assert_called_once()

    def test_key_normalization_on_put(self, client, mock_boto3_client):
        """测试上传时 key 规范化。"""
        mock_boto3_client.head_bucket.return_value = {}
        mock_boto3_client.put_object.return_value = {}

        client.put("/path//to///file.txt/", b"content", "text/plain")

        call_args = mock_boto3_client.put_object.call_args[1]
        assert call_args['Key'] == 'path/to/file.txt'

    def test_invalid_key_raises_error(self, client, mock_boto3_client):
        """测试无效 key 抛出异常。"""
        with pytest.raises(ValueError, match="Key cannot be empty"):
            client.put("", b"content", "text/plain")

        with pytest.raises(ValueError, match="path traversal"):
            client.put("path/../file.txt", b"content", "text/plain")
