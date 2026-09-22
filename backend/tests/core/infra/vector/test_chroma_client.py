"""ChromaClient 单元测试（使用 Mock）。

需要真实 ChromaDB 服务或跳过测试：
pytest -m "not integration"
"""

from unittest.mock import Mock, patch, MagicMock

import pytest

from boagent.core.infra.vector.chroma import ChromaClient

# 标记所有测试为集成测试
pytestmark = pytest.mark.integration


class TestChromaClientLifecycle:
    """测试生命周期管理。"""

    @patch('boagent.core.infra.vector.chroma.chromadb.PersistentClient')
    def test_startup(self, mock_client_cls):
        """测试启动连接。"""
        mock_client = Mock()
        mock_client_cls.return_value = mock_client

        client = ChromaClient(persist_directory=".data/chroma")

        client.startup()

        mock_client_cls.assert_called_once_with(path=".data/chroma")
        assert client._client is not None

    @patch('boagent.core.infra.vector.chroma.chromadb.PersistentClient')
    def test_startup_already_connected(self, mock_client_cls):
        """测试重复启动。"""
        client = ChromaClient()
        client._client = Mock()

        client.startup()

        # 不应该再次创建客户端
        mock_client_cls.assert_not_called()

    def test_shutdown(self):
        """测试关闭连接。"""
        client = ChromaClient()
        client._client = Mock()

        client.shutdown()

        assert client._client is None

    def test_health_check_healthy(self):
        """测试健康检查 - 正常。"""
        client = ChromaClient()
        client._client = Mock()

        assert client.health_check() is True

    def test_health_check_unhealthy(self):
        """测试健康检查 - 异常。"""
        client = ChromaClient()

        assert client.health_check() is False


class TestChromaClientCollectionManagement:
    """测试集合管理。"""

    def test_create_collection(self):
        """测试创建集合。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_or_create_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        client.create_collection(name="test_coll", dimension=768)

        mock_client.get_or_create_collection.assert_called_once_with(
            name="test_coll",
            metadata={"dimension": 768, "hnsw:space": "cosine"}
        )

    def test_create_collection_not_connected(self):
        """测试未连接时创建集合。"""
        client = ChromaClient()

        with pytest.raises(RuntimeError, match="Not connected"):
            client.create_collection(name="test_coll", dimension=768)

    def test_drop_collection(self):
        """测试删除集合。"""
        mock_client = Mock()

        client = ChromaClient()
        client._client = mock_client

        client.drop_collection(name="test_coll")

        mock_client.delete_collection.assert_called_once_with("test_coll")

    def test_collection_exists_true(self):
        """测试检查集合存在性 - 存在。"""
        mock_client = Mock()
        mock_client.list_collections.return_value = [
            Mock(name="test_coll"),
            Mock(name="other_coll")
        ]

        client = ChromaClient()
        client._client = mock_client

        assert client.collection_exists("test_coll") is True

    def test_collection_exists_false(self):
        """测试检查集合存在性 - 不存在。"""
        mock_client = Mock()
        mock_client.list_collections.return_value = [
            Mock(name="other_coll")
        ]

        client = ChromaClient()
        client._client = mock_client

        assert client.collection_exists("test_coll") is False

    def test_list_collections(self):
        """测试列出所有集合。"""
        mock_client = Mock()
        mock_client.list_collections.return_value = [
            Mock(name="coll1"),
            Mock(name="coll2")
        ]

        client = ChromaClient()
        client._client = mock_client

        collections = client.list_collections()

        assert collections == ["coll1", "coll2"]

    def test_get_collection_stats(self):
        """测试获取集合统计信息。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.count.return_value = 100
        mock_collection.metadata = {"dimension": 768}
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        stats = client.get_collection_stats("test_coll")

        assert stats["count"] == 100
        assert stats["dimension"] == 768


class TestChromaClientVectorOperations:
    """测试向量操作。"""

    def test_insert_without_metadata(self):
        """测试插入向量（无元数据）。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        ids = client.insert(
            collection="test_coll",
            documents=["doc1", "doc2"],
            embeddings=[[0.1, 0.2], [0.3, 0.4]],
        )

        assert len(ids) == 2
        mock_collection.add.assert_called_once()
        call_args = mock_collection.add.call_args
        assert len(call_args[1]["ids"]) == 2
        assert call_args[1]["metadatas"] is None

    def test_insert_with_metadata(self):
        """测试插入向量（带元数据）。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        ids = client.insert(
            collection="test_coll",
            documents=["doc1"],
            embeddings=[[0.1, 0.2]],
            metadatas=[{"key": "value"}],
        )

        assert len(ids) == 1
        call_args = mock_collection.add.call_args
        assert call_args[1]["metadatas"] == [{"key": "value"}]

    def test_get_by_id(self):
        """测试通过 ID 获取向量。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.get.return_value = {
            "ids": ["id1"],
            "documents": ["doc1"],
            "metadatas": [{"key": "value"}],
            "embeddings": [[0.1, 0.2]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        result = client.get_by_id("test_coll", "id1")

        assert result is not None
        assert result["id"] == "id1"
        assert result["document"] == "doc1"
        assert result["metadata"] == {"key": "value"}
        assert result["embedding"] == [0.1, 0.2]

    def test_get_by_id_not_found(self):
        """测试获取不存在的向量。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.get.return_value = {"ids": []}
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        result = client.get_by_id("test_coll", "id1")

        assert result is None

    def test_get_by_ids(self):
        """测试批量获取向量。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.get.return_value = {
            "ids": ["id1", "id2"],
            "documents": ["doc1", "doc2"],
            "metadatas": [{"k1": "v1"}, {"k2": "v2"}],
            "embeddings": [[0.1, 0.2], [0.3, 0.4]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        results = client.get_by_ids("test_coll", ["id1", "id2"])

        assert len(results) == 2
        assert results[0]["id"] == "id1"
        assert results[1]["id"] == "id2"

    def test_update_metadata(self):
        """测试更新元数据。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        client.update_metadata("test_coll", "id1", {"new_key": "new_value"})

        mock_collection.update.assert_called_once_with(
            ids=["id1"],
            metadatas=[{"new_key": "new_value"}]
        )

    def test_delete(self):
        """测试删除向量。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        client.delete(collection="test_coll", ids=["id1", "id2"])

        mock_collection.delete.assert_called_once_with(ids=["id1", "id2"])

    def test_count(self):
        """测试计数。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.count.return_value = 42
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        count = client.count("test_coll")

        assert count == 42


class TestChromaClientSearch:
    """测试相似度搜索。"""

    def test_similarity_search(self):
        """测试相似度搜索。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "ids": [["id1", "id2"]],
            "documents": [["doc1", "doc2"]],
            "metadatas": [[{"k1": "v1"}, {"k2": "v2"}]],
            "distances": [[0.1, 0.2]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        results = client.similarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
        )

        assert len(results) == 2
        assert results[0]["id"] == "id1"
        assert results[0]["score"] == 0.9  # 1 - 0.1
        assert results[1]["score"] == 0.8  # 1 - 0.2

    def test_similarity_search_with_filter(self):
        """测试带过滤条件的搜索。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        client.similarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
            filter={"age": {"$gte": 18}},
        )

        # 验证 filter 被转换
        call_args = mock_collection.query.call_args
        assert "where" in call_args[1]
        assert call_args[1]["where"] == {"age": {"$gte": 18}}

    def test_similarity_search_empty_results(self):
        """测试空搜索结果。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        results = client.similarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
        )

        assert results == []


@pytest.mark.asyncio
class TestChromaClientAsync:
    """测试异步方法。"""

    @patch('boagent.core.infra.vector.chroma.chromadb.PersistentClient')
    async def test_astartup(self, mock_client_cls):
        """测试异步启动。"""
        mock_client = Mock()
        mock_client_cls.return_value = mock_client

        client = ChromaClient()

        await client.astartup()

        mock_client_cls.assert_called_once()
        assert client._client is not None

    async def test_ainsert(self):
        """测试异步插入。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        ids = await client.ainsert(
            collection="test_coll",
            documents=["doc1"],
            embeddings=[[0.1, 0.2]],
        )

        assert len(ids) == 1
        mock_collection.add.assert_called_once()

    async def test_asimilarity_search(self):
        """测试异步搜索。"""
        mock_client = Mock()
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "ids": [["id1"]],
            "documents": [["doc1"]],
            "metadatas": [[{"k": "v"}]],
            "distances": [[0.1]]
        }
        mock_client.get_collection.return_value = mock_collection

        client = ChromaClient()
        client._client = mock_client

        results = await client.asimilarity_search(
            collection="test_coll",
            query_embedding=[0.1, 0.2],
            k=10,
        )

        assert len(results) == 1
        assert results[0]["id"] == "id1"
