"""测试 S3Client 的 key 规范化逻辑。"""

import pytest

from boagent.core.infra.storage.s3 import S3Client


class TestKeyNormalization:
    """测试 key 规范化。"""

    @pytest.fixture
    def client(self):
        """创建测试用 S3Client（不会真正连接）。"""
        return S3Client(
            endpoint="http://localhost:9000",
            access_key="test",
            secret_key="test",
            bucket="test-bucket"
        )

    def test_remove_leading_slash(self, client):
        """测试去除前导斜杠。"""
        assert client._normalize_key("/path/file.txt") == "path/file.txt"
        assert client._normalize_key("///path/file.txt") == "path/file.txt"

    def test_remove_trailing_slash(self, client):
        """测试去除尾部斜杠。"""
        assert client._normalize_key("path/file.txt/") == "path/file.txt"
        assert client._normalize_key("path/file.txt///") == "path/file.txt"

    def test_merge_multiple_slashes(self, client):
        """测试合并多个连续斜杠。"""
        assert client._normalize_key("path//to///file.txt") == "path/to/file.txt"
        assert client._normalize_key("a//b//c") == "a/b/c"

    def test_reject_empty_key(self, client):
        """测试拒绝空 key。"""
        with pytest.raises(ValueError, match="Key cannot be empty"):
            client._normalize_key("")

        with pytest.raises(ValueError, match="Key cannot be empty"):
            client._normalize_key("   ")

        with pytest.raises(ValueError, match="Key cannot be empty after normalization"):
            client._normalize_key("///")

    def test_reject_path_traversal(self, client):
        """测试防止路径穿越。"""
        with pytest.raises(ValueError, match="path traversal"):
            client._normalize_key("path/../file.txt")

        with pytest.raises(ValueError, match="path traversal"):
            client._normalize_key("../secret.txt")

        with pytest.raises(ValueError, match="path traversal"):
            client._normalize_key("path/../../secret.txt")

    def test_valid_keys(self, client):
        """测试有效的 key。"""
        assert client._normalize_key("file.txt") == "file.txt"
        assert client._normalize_key("path/to/file.txt") == "path/to/file.txt"
        assert client._normalize_key("workspace/agent-123/output.json") == "workspace/agent-123/output.json"

    def test_combined_normalization(self, client):
        """测试组合规范化。"""
        assert client._normalize_key("/path//to///file.txt/") == "path/to/file.txt"
        assert client._normalize_key("///a//b//c///") == "a/b/c"
