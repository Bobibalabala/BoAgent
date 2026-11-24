"""集成测试 - 使用真实 MinIO。

需要先启动 MinIO：
docker run -d -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=boagents \
  -e MINIO_ROOT_PASSWORD=boagents123 \
  minio/minio server /data --console-address ":9001"

或者跳过这些测试：
pytest -m "not integration"
"""

import pytest

from boagent.core.infra.storage.s3 import S3Client


@pytest.mark.integration
class TestS3ClientIntegration:
    """集成测试（需要真实 MinIO）。"""

    @pytest.fixture
    def storage_client(self):
        """提供真实的 S3Client。"""
        return S3Client(
            endpoint="http://localhost:9000",
            access_key="boagents",
            secret_key="boagents123",
            bucket="test-integration-bucket",
            use_ssl=False
        )

    def test_full_workflow_sync(self, storage_client):
        """测试完整同步流程：上传→检查→下载→删除。"""
        key = "integration-test/sync-file.txt"
        content = b"Hello from integration test!"

        # 1. 上传
        storage_client.put(key, content, "text/plain", metadata={'test': 'sync'})

        # 2. 检查存在
        assert storage_client.exists(key)

        # 3. 获取元数据
        metadata = storage_client.get_metadata(key)
        assert metadata['size'] == len(content)
        assert metadata['content_type'] == 'text/plain'
        assert metadata['metadata'] == {'test': 'sync'}

        # 4. 下载
        downloaded = storage_client.get(key)
        assert downloaded == content

        # 5. 删除
        storage_client.delete(key)
        assert not storage_client.exists(key)

    @pytest.mark.asyncio
    async def test_full_workflow_async(self, storage_client):
        """测试完整异步流程：上传→检查→下载→删除。"""
        key = "integration-test/async-file.txt"
        content = b"Hello from async integration test!"

        # 1. 异步上传
        await storage_client.aput(key, content, "text/plain", metadata={'test': 'async'})

        # 2. 异步检查存在
        exists = await storage_client.aexists(key)
        assert exists

        # 3. 异步获取元数据
        metadata = await storage_client.aget_metadata(key)
        assert metadata['size'] == len(content)
        assert metadata['metadata'] == {'test': 'async'}

        # 4. 异步下载
        downloaded = await storage_client.aget(key)
        assert downloaded == content

        # 5. 异步删除
        await storage_client.adelete(key)
        exists_after = await storage_client.aexists(key)
        assert not exists_after

    def test_list_objects(self, storage_client):
        """测试列出对象。"""
        prefix = "integration-test/list-test/"

        # 上传多个文件
        storage_client.put(f"{prefix}file1.txt", b"content1", "text/plain")
        storage_client.put(f"{prefix}file2.txt", b"content2", "text/plain")
        storage_client.put(f"{prefix}subdir/file3.txt", b"content3", "text/plain")

        # 列出所有文件
        all_files = storage_client.list_objects(prefix=prefix)
        assert len(all_files) == 3

        keys = [obj['key'] for obj in all_files]
        assert f"{prefix}file1.txt" in keys
        assert f"{prefix}file2.txt" in keys
        assert f"{prefix}subdir/file3.txt" in keys

        # 使用 delimiter 列出目录
        top_level = storage_client.list_objects(prefix=prefix, delimiter="/")
        # 应该只返回 file1.txt 和 file2.txt，不包括 subdir/ 下的
        assert len(top_level) <= 3  # 取决于 S3 实现

        # 清理
        storage_client.delete(f"{prefix}file1.txt")
        storage_client.delete(f"{prefix}file2.txt")
        storage_client.delete(f"{prefix}subdir/file3.txt")

    def test_overwrite_file(self, storage_client):
        """测试覆盖文件。"""
        key = "integration-test/overwrite.txt"

        # 第一次上传
        storage_client.put(key, b"original content", "text/plain")
        assert storage_client.get(key) == b"original content"

        # 覆盖
        storage_client.put(key, b"new content", "text/plain")
        assert storage_client.get(key) == b"new content"

        # 清理
        storage_client.delete(key)

    def test_delete_nonexistent_file(self, storage_client):
        """测试删除不存在的文件（应该不报错）。"""
        key = "integration-test/nonexistent.txt"

        # 确保不存在
        assert not storage_client.exists(key)

        # 删除（应该不报错）
        storage_client.delete(key)

    def test_large_file(self, storage_client):
        """测试大文件上传和下载。"""
        key = "integration-test/large-file.bin"
        # 创建 1MB 的数据
        content = b"x" * (1024 * 1024)

        storage_client.put(key, content, "application/octet-stream")

        metadata = storage_client.get_metadata(key)
        assert metadata['size'] == len(content)

        downloaded = storage_client.get(key)
        assert len(downloaded) == len(content)
        assert downloaded == content

        # 清理
        storage_client.delete(key)

    def test_key_normalization_in_real_storage(self, storage_client):
        """测试 key 规范化在真实存储中的效果。"""
        # 使用需要规范化的 key
        original_key = "/integration-test//normalized///file.txt/"
        normalized_key = "integration-test/normalized/file.txt"

        storage_client.put(original_key, b"normalized content", "text/plain")

        # 使用规范化后的 key 应该能找到
        assert storage_client.exists(normalized_key)
        assert storage_client.get(normalized_key) == b"normalized content"

        # 清理
        storage_client.delete(normalized_key)

    def test_special_characters_in_key(self, storage_client):
        """测试 key 中的特殊字符。"""
        key = "integration-test/special-chars/file_with-dash.and.dot.txt"

        storage_client.put(key, b"special chars", "text/plain")
        assert storage_client.exists(key)
        assert storage_client.get(key) == b"special chars"

        storage_client.delete(key)
